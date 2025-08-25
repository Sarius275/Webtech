from fastapi import HTTPException, Depends
from fastapi.responses import StreamingResponse
from uuid import UUID
from pydantic import BaseModel
from loguru import logger

from restapi.routes.versioning import get_llm_router
from restapi.routes.dependencies import get_chat_service, get_god_service, get_llm_service
from restapi.models.chat import ChatMessageCreateRequestModel
from restapi.routes.exceptions import EntityNotFoundError
from restapi.routes.auth import get_current_user, get_raw_token
from restapi.models.user.user import User


class LlmRequestModel(BaseModel):
    user_id: UUID
    chat_id: UUID
    user_message: str

class LlmResponseModel(BaseModel):
    reply: str

class GodCreationRequestModel(BaseModel):
    basic_concept: str
    mythology: str
    domain: str

class GodCreationResponseModel(BaseModel):
    god_data: dict

class GodEnhancementRequestModel(BaseModel):
    god_id: UUID
    enhancement_request: str

class GodEnhancementResponseModel(BaseModel):
    enhanced_god_data: dict


llm_router = get_llm_router()

@llm_router.post("/chat/generate")
async def generate_god_chat_response(
    request: LlmRequestModel,
    current_user: User = Depends(get_current_user),
    chat_service = Depends(get_chat_service),
    god_service = Depends(get_god_service),
    llm_service = Depends(get_llm_service)
):
    """
    Generiert eine spezialisierte Chat-Antwort eines Gottes mit optimiertem Roleplay-Prompt.
    Berücksichtigt Gott-Persönlichkeit, Mythologie und Nachrichtenverlauf.
    """
    try:
        try:
            chat = chat_service.get_chat_by_id(request.chat_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Chat nicht gefunden oder keine Berechtigung")

        try:
            god = god_service.get_god_by_id(chat.god_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        chat_messages = chat_service.get_chat_messages(request.chat_id, current_user.id)

        async def token_generator():
            buffer = []
            async for token in llm_service.generate_god_chat_response(
                god_data=god.__dict__,
                chat_messages=[msg.__dict__ for msg in chat_messages],
                user_message=request.user_message
            ):
                buffer.append(token)
                yield token

            # Nach dem Streaming komplette Antwort speichern
            final_reply = "".join(buffer).strip()
            if final_reply:
                chat_service.add_message(
                    chat_id=request.chat_id,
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


@llm_router.post("/gods/create", response_model=GodCreationResponseModel)
async def create_god_with_llm(
    request: GodCreationRequestModel,
    current_user: User = Depends(get_current_user),
    raw_token: str = Depends(get_raw_token),
    god_service = Depends(get_god_service),
    llm_service = Depends(get_llm_service)
):
    """
    Erstellt einen neuen Gott mit LLM-Unterstützung und Wikipedia-Recherche.
    Nutzt spezialisierte Prompts für authentische mythologische Götter-Erstellung.
    """
    try:
        god_data = await llm_service.create_god_with_llm(
            user_token=raw_token,
            basic_concept=request.basic_concept,
            mythology=request.mythology,
            domain=request.domain
        )

        if not god_data:
            raise HTTPException(status_code=500, detail="LLM konnte keinen Gott erstellen")

        # Gott in Datenbank erstellen
        from restapi.models.god.requests.god_create import GodCreateRequestModel

        god_create_request = GodCreateRequestModel(
            name=god_data.get("name"),
            mythology=request.mythology,
            domain=request.domain,
            description=god_data.get("description"),
            personality=god_data.get("personality"),
            appearance=god_data.get("appearance"),
            powers=god_data.get("powers"),
            background_story=god_data.get("background_story")
        )

        created_god = god_service.create_god(god_create_request, current_user.id)

        if not created_god:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern des erstellten Gottes")

        return GodCreationResponseModel(god_data=created_god.__dict__)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Erstellung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")


@llm_router.post("/gods/enhance", response_model=GodEnhancementResponseModel)
async def enhance_god_with_llm(
    request: GodEnhancementRequestModel,
    current_user: User = Depends(get_current_user),
    raw_token: str = Depends(get_raw_token),
    god_service = Depends(get_god_service),
    llm_service = Depends(get_llm_service)
):
    """
    Verbessert einen bestehenden Gott mit LLM-Unterstützung.
    Nutzt spezialisierte Prompts für gezielte Götter-Verbesserung.
    """
    try:
        try:
            god = god_service.get_god_by_id(request.god_id, current_user.id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        enhanced_data = await llm_service.enhance_god_with_llm(
            user_token=raw_token,
            god_data=god.__dict__,
            enhancement_request=request.enhancement_request
        )

        if not enhanced_data:
            raise HTTPException(status_code=500, detail="LLM konnte den Gott nicht verbessern")

        from restapi.models.god.requests.god_update import GodUpdateRequestModel

        god_update_request = GodUpdateRequestModel(
            name=enhanced_data.get("name", god.name),
            description=enhanced_data.get("description", god.description),
            personality=enhanced_data.get("personality", god.personality),
            appearance=enhanced_data.get("appearance", god.appearance),
            powers=enhanced_data.get("powers", god.powers),
            background_story=enhanced_data.get("background_story", god.background_story)
        )

        updated_god = god_service.update_god(request.god_id, god_update_request, current_user.id)

        if not updated_god:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern der Gott-Verbesserungen")

        return GodEnhancementResponseModel(enhanced_god_data=updated_god.__dict__)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Verbesserung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")
