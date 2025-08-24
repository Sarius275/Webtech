from fastapi import HTTPException
from uuid import UUID
from pydantic import BaseModel
from loguru import logger

from restapi.routes.versioning import get_llm_router
from restapi.services.chat_service import ChatService
from restapi.services.god_service import GodService
from restapi.services.llm_service import LlmService
from restapi.models.chat import ChatMessageCreateRequestModel
from restapi.routes.exceptions import EntityNotFoundError


class LlmRequestModel(BaseModel):
    user_id: UUID
    chat_id: UUID
    user_message: str

class LlmResponseModel(BaseModel):
    reply: str

class GodCreationRequestModel(BaseModel):
    user_id: UUID
    basic_concept: str
    mythology: str
    domain: str

class GodCreationResponseModel(BaseModel):
    god_data: dict

class GodEnhancementRequestModel(BaseModel):
    user_id: UUID
    god_id: UUID
    enhancement_request: str

class GodEnhancementResponseModel(BaseModel):
    enhanced_god_data: dict


llm_router = get_llm_router()

chat_service = ChatService()
god_service = GodService()
llm_service = LlmService()

@llm_router.post("/chat/generate", response_model=LlmResponseModel)
async def generate_god_chat_response(request: LlmRequestModel):
    """
    Generiert eine spezialisierte Chat-Antwort eines Gottes mit optimiertem Roleplay-Prompt.
    Berücksichtigt Gott-Persönlichkeit, Mythologie und Nachrichtenverlauf.
    """
    try:
        # 1. Chat und Ownership prüfen
        try:
            chat = chat_service.get_chat_by_id(request.chat_id, request.user_id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Chat nicht gefunden oder keine Berechtigung")

        # 2. Gott prüfen
        try:
            god = god_service.get_god_by_id(chat.god_id, request.user_id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        # 3. Nachrichtenverlauf holen
        chat_messages = chat_service.get_chat_messages(request.chat_id, request.user_id)

        # 4. Spezialisierte Gott-Chat-Antwort generieren
        reply = await llm_service.generate_god_chat_response(
            god_data=god.__dict__,
            chat_messages=[msg.__dict__ for msg in chat_messages],
            user_message=request.user_message
        )

        if not reply:
            raise HTTPException(status_code=500, detail="LLM konnte keine Antwort generieren")

        # 5. Antwort speichern
        saved_message = chat_service.add_message(
            chat_id=request.chat_id,
            message_data=ChatMessageCreateRequestModel(content=reply, sender_type="god"),
            user_id=request.user_id,
            sender_type="god"
        )

        if not saved_message:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern der LLM-Antwort")

        return LlmResponseModel(reply=saved_message.content)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler im Chat-LLM-Endpunkt: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")


@llm_router.post("/gods/create", response_model=GodCreationResponseModel)
async def create_god_with_llm(request: GodCreationRequestModel):
    """
    Erstellt einen neuen Gott mit LLM-Unterstützung und Wikipedia-Recherche.
    Nutzt spezialisierte Prompts für authentische mythologische Götter-Erstellung.
    """
    try:
        from restapi.routes.dependencies import get_current_user_from_request

        # User-Token für MCP-Tools benötigt - hier müsste der aktuelle Token übergeben werden
        # Für jetzt verwenden wir eine vereinfachte Version
        user_token = "placeholder_token"  # TODO: Echter Token aus Request

        # LLM-gestützte Gott-Erstellung
        god_data = await llm_service.create_god_with_llm(
            user_token=user_token,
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

        created_god = god_service.create_god(god_create_request, request.user_id)

        if not created_god:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern des erstellten Gottes")

        return GodCreationResponseModel(god_data=created_god.__dict__)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Erstellung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")


@llm_router.post("/gods/enhance", response_model=GodEnhancementResponseModel)
async def enhance_god_with_llm(request: GodEnhancementRequestModel):
    """
    Verbessert einen bestehenden Gott mit LLM-Unterstützung.
    Nutzt spezialisierte Prompts für gezielte Götter-Verbesserung.
    """
    try:
        # 1. Gott prüfen und laden
        try:
            god = god_service.get_god_by_id(request.god_id, request.user_id)
        except EntityNotFoundError:
            raise HTTPException(status_code=404, detail="Gott nicht gefunden oder keine Berechtigung")

        # User-Token für MCP-Tools
        user_token = "placeholder_token"  # TODO: Echter Token aus Request

        # 2. LLM-gestützte Gott-Verbesserung
        enhanced_data = await llm_service.enhance_god_with_llm(
            user_token=user_token,
            god_data=god.__dict__,
            enhancement_request=request.enhancement_request
        )

        if not enhanced_data:
            raise HTTPException(status_code=500, detail="LLM konnte den Gott nicht verbessern")

        # 3. Gott in Datenbank aktualisieren
        from restapi.models.god.requests.god_update import GodUpdateRequestModel

        god_update_request = GodUpdateRequestModel(
            name=enhanced_data.get("name", god.name),
            description=enhanced_data.get("description", god.description),
            personality=enhanced_data.get("personality", god.personality),
            appearance=enhanced_data.get("appearance", god.appearance),
            powers=enhanced_data.get("powers", god.powers),
            background_story=enhanced_data.get("background_story", god.background_story)
        )

        updated_god = god_service.update_god(request.god_id, god_update_request, request.user_id)

        if not updated_god:
            raise HTTPException(status_code=500, detail="Fehler beim Speichern der Gott-Verbesserungen")

        return GodEnhancementResponseModel(enhanced_god_data=updated_god.__dict__)

    except HTTPException as http_exc:
        raise http_exc
    except Exception as exc:
        logger.error(f"Fehler bei LLM-Gott-Verbesserung: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")


# Legacy-Endpunkt für Rückwärtskompatibilität
@llm_router.post("/generate", response_model=LlmResponseModel)
async def generate_llm_reply(request: LlmRequestModel):
    """
    DEPRECATED: Verwenden Sie /chat/generate für bessere Chat-Antworten.
    Legacy-Endpunkt für allgemeine LLM-Antworten.
    """
    # Delegiert an den spezialisierten Chat-Endpunkt
    return await generate_god_chat_response(request)
