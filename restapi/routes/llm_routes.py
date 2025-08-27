from fastapi import HTTPException, Depends
from fastapi.responses import StreamingResponse
from loguru import logger
from uuid import UUID
from typing import List

from restapi.routes.versioning import get_llm_router
from restapi.routes.dependencies import get_chat_service, get_god_service, get_llm_service
from restapi.models import User
from restapi.models.chat import ChatMessageCreateRequestModel
from restapi.models.god import GodCreateRequestModel, GodUpdateRequestModel, GodResponseModel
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
    basic_concept: str,
    mythology: str,
    domain: str,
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
            basic_concept=basic_concept,
            mythology=mythology,
            domain=domain
        )

        if not god_data_dict:
            raise HTTPException(status_code=500, detail="LLM konnte keinen Gott erstellen")

        god_create_request = GodCreateRequestModel(
            name=god_data_dict.get("name"),
            mythology=mythology,
            domain=domain,
            description=god_data_dict.get("description"),
            personality=god_data_dict.get("personality"),
            appearance=god_data_dict.get("appearance"),
            powers=god_data_dict.get("powers"),
            background_story=god_data_dict.get("background_story")
        )

        created_god = god_service.create_god(god_create_request, current_user.id)
        if not created_god:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern des erstellten Gottes")

        return GodResponseModel.convert(created_god)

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
    Nutzt die Standard-GodUpdateRequestModel-Struktur.
    """
    try:
        # Gott abrufen
        try:
            god = god_service.get_god_by_id(god_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        enhanced_data = await llm_service.enhance_god_with_llm(
            user_token=raw_token,
            god_data=god.to_dict(),
            enhancement_request=enhancement_request
        )

        if not enhanced_data:
            raise HTTPException(status_code=500, detail="LLM konnte den Gott nicht verbessern")

        god_update_request = GodUpdateRequestModel(
            name=enhanced_data.get("name", god.name),
            description=enhanced_data.get("description", god.description),
            personality=enhanced_data.get("personality", god.personality),
            appearance=enhanced_data.get("appearance", god.appearance),
            powers=enhanced_data.get("powers", god.powers),
            background_story=enhanced_data.get("background_story", god.background_story),
            domain=enhanced_data.get("domain"),
            mythology=enhanced_data.get("mythology")
        )

        updated_god = god_service.update_god(god_id, god_update_request, current_user.id)
        return GodResponseModel.convert(updated_god)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Verbesserung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")
