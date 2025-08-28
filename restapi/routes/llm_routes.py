from fastapi import HTTPException, Depends
from fastapi.responses import StreamingResponse
from loguru import logger
from uuid import UUID
from typing import List

from restapi.models.god.requests.god_create_with_llm import GodCreateWithLLMRequestModel
from restapi.routes.versioning import get_llm_router
from restapi.routes.dependencies import get_chat_service, get_god_service, get_llm_service
from restapi.models import User
from restapi.models.chat import ChatMessageCreateRequestModel
from restapi.models.god import GodResponseModel
from restapi.routes.auth import get_current_user, get_raw_token
from restapi.routes.exceptions import EntityNotFoundError

llm_router = get_llm_router()

@llm_router.post("/chats/{chat_id}/generate")
async def generate_god_chat_response(
    chat_message: ChatMessageCreateRequestModel,
    chat_id: UUID,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service),
    god_service = Depends(get_god_service),
    llm_service = Depends(get_llm_service)
):
    """
    Generiert eine spezialisierte Chat-Antwort eines Gottes über den LLM-Service.
    Liefert das Ergebnis als Streaming-Response an das Frontend.
    """
    try:
        # Chat abrufen und Ownership prüfen
        try:
            chat = chat_service.get_chat_by_id(chat_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Chat nicht gefunden oder keine Berechtigung")

        # Gott abrufen und Ownership prüfen
        try:
            god = god_service.get_god_by_id(chat.god_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        chat_messages = chat_service.get_chat_messages(chat_id, current_user.id)

        async def token_generator():
            buffer: List[str] = []
            async for token in llm_service.generate_god_chat_response(
                god_data=god.to_dict(),
                chat_messages=[msg.to_dict() for msg in chat_messages],
                user_message=chat_message.content
            ):
                buffer.append(token)
                yield token

            # Vollständige Antwort speichern
            final_reply = "".join(buffer).strip()
            if final_reply:
                chat_service.add_message(
                    chat_id=chat_id,
                    message_data=ChatMessageCreateRequestModel(content=final_reply, sender_type="god"),
                    user_id=current_user.id,
                    sender_type="god"
                )

        return StreamingResponse(token_generator(), media_type="text/plain")

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler im Chat-LLM-Endpunkt: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")


@llm_router.post("/gods/create", response_model=GodResponseModel, status_code=201)
async def create_god_with_llm(
    god_data: GodCreateWithLLMRequestModel,
    current_user: User = Depends(get_current_user),
    raw_token: str = Depends(get_raw_token),
    god_service = Depends(get_god_service),
    llm_service = Depends(get_llm_service)
):
    """
    Erstellt einen neuen Gott über den LLM-Service.
    Nutzt die Standard-GodCreateRequestModel-Struktur.
    """
    try:
        # LLM erzeugt die Daten
        god_data_dict = await llm_service.create_god_with_llm(
            user_token=raw_token,
            basic_concept=god_data["basic_concept"],
            mythology=god_data["mythology"],
            domain=god_data["domain"]
        )

        if not god_data_dict:
            raise HTTPException(status_code=500, detail="LLM konnte keinen Gott erstellen")

        generated_god = god_data_dict["god"]

        if not generated_god:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern des erstellten Gottes")

        return GodResponseModel.convert(generated_god)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Erstellung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")


@llm_router.post("/gods/enhance", response_model=GodResponseModel)
async def enhance_god_with_llm(
    god_id: UUID,
    enhancement_request: str,
    current_user: User = Depends(get_current_user),
    raw_token: str = Depends(get_raw_token),
    god_service = Depends(get_god_service),
    llm_service = Depends(get_llm_service)
):
    """
    Verbessert einen bestehenden Gott über den LLM-Service.
    Persistenz erfolgt über MCP-Tool `update_god_with_context`.
    """
    try:
        # Sicherstellen, dass der Gott existiert (Autorisierung)
        try:
            god = god_service.get_god_by_id(god_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        enhanced_result = await llm_service.enhance_god_with_llm(
            user_token=raw_token,
            god_data=god.to_dict(),
            enhancement_request=enhancement_request
        )

        if not enhanced_result or "god" not in enhanced_result:
            raise HTTPException(status_code=500, detail="LLM konnte den Gott nicht verbessern")

        return GodResponseModel.convert(enhanced_result["god"])

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Verbesserung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")
