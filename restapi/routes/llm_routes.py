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


llm_router = get_llm_router()

chat_service = ChatService()
god_service = GodService()
llm_service = LlmService()

@llm_router.post("/generate", response_model=LlmResponseModel)
async def generate_llm_reply(request: LlmRequestModel):
    """
    Generiert eine Antwort des Gottes über das LLM und speichert sie im Chat.
    Ownership wird geprüft, Nachrichtenverlauf wird berücksichtigt.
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
        llm_messages = []

        # System-Prompt basierend auf Gott hinzufügen
        llm_messages.append({
            "role": "system",
            "content": f"Du bist {god.name}, ein Gott der {god.mythology} Mythologie. "
                       f"Antworte freundlich, weise und passend zur Persönlichkeit."
        })

        for msg in chat_messages:
            role = "user" if msg.sender_type == "user" else "assistant"
            llm_messages.append({"role": role, "content": msg.content})

        # Neue Nachricht des Users anhängen
        llm_messages.append({"role": "user", "content": request.user_message})

        # 4. LLM aufrufen
        reply = await llm_service.generate_chat_completion(llm_messages)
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
        logger.error(f"Fehler im LLM-Endpunkt: {exc}")
        raise HTTPException(status_code=500, detail="Interner Serverfehler")
