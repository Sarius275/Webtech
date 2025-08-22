from typing import List
from uuid import UUID
from loguru import logger

from restapi.repositories.chat_repository import ChatRepository
from restapi.repositories.god_repository import GodRepository
from restapi.models.chat import (
    ChatCreateRequestModel,
    ChatMessageCreateRequestModel,
    ChatResponseModel,
    ChatMessageResponseModel
)
from restapi.routes.exceptions import EntityNotFoundError, ValidationError, handle_repository_error
from restapi.services.llm_service import LlmService


class ChatService:
    """Service für Chat-Logik und Interaktionen.

    Worum/Wofür:
    - Validiert Besitzrechte (User kann nur mit eigenen Göttern chatten)
    - Kapselt Repository-Aufrufe und Fehlerabbildung
    - Erleichtert Tests (keine HTTP-spezifische Logik im Service)
    """

    def __init__(self, chat_repository: ChatRepository, god_repository: GodRepository = None):
        self.chat_repo = chat_repository
        self.god_repo = god_repository
        self.llm_service = LlmService()

    def _validate_chat_ownership(self, chat_id: UUID, user_id: UUID):
        """Hilfsmethode: Stellt sicher, dass ein Chat existiert und dem User gehört."""
        chat = self.chat_repo.get_by_id(chat_id)
        if not chat or chat.user_id != user_id:
            raise EntityNotFoundError("Chat", chat_id)
        return chat

    def _validate_god_ownership(self, god_id: UUID, user_id: UUID):
        """Hilfsmethode: Stellt sicher, dass ein Gott existiert und dem User gehört."""
        if self.god_repo:
            god = self.god_repo.get_by_id(god_id)
            if not god or god.user_id != user_id:
                raise EntityNotFoundError("Gott", god_id)
            return god
        return None

    def create_chat(self, chat_data: ChatCreateRequestModel, user_id: UUID) -> ChatResponseModel | None:
        """
        Erstellt einen neuen Chat mit Validierung.
        """
        self._validate_god_ownership(chat_data.god_id, user_id)

        try:
            chat_response = self.chat_repo.create_chat(chat_data, user_id)
            if chat_response is None:
                raise ValidationError("Chat konnte nicht erstellt werden")

            logger.info(f"Chat '{chat_data.title}' erfolgreich erstellt für User {user_id}")
            return chat_response

        except Exception as chat_creation_exception:
            if "nicht gefunden" in str(chat_creation_exception) or "keine Berechtigung" in str(chat_creation_exception):
                raise EntityNotFoundError("Gott", chat_data.god_id)
            handle_repository_error("Erstellung", "Chat", chat_creation_exception)

    def get_user_chats(self, user_id: UUID) -> List[ChatResponseModel] | None:
        """Holt alle Chats eines Users."""
        try:
            chats = self.chat_repo.get_by_user_id(user_id)
            return [ChatResponseModel.convert(chat) for chat in chats]
        except Exception as chats_retrieval_exception:
            handle_repository_error("Abrufen", "Chats", chats_retrieval_exception)

    def get_chat_by_id(self, chat_id: UUID, user_id: UUID, include_messages: bool = False) -> ChatResponseModel | None:
        """Holt einen spezifischen Chat und prüft Besitzrechte."""
        try:
            chat = self._validate_chat_ownership(chat_id, user_id)
            return ChatResponseModel.convert(chat, include_messages=include_messages)
        except EntityNotFoundError:
            raise
        except Exception as chat_retrieval_exception:
            handle_repository_error("Abrufen", "Chat", chat_retrieval_exception)

    def add_message(
        self, chat_id: UUID, message_data: ChatMessageCreateRequestModel,
        user_id: UUID, sender_type: str = "user"
    ) -> ChatMessageResponseModel | None:
        """Fügt eine Nachricht zu einem Chat hinzu und prüft Berechtigung."""
        try:
            self._validate_chat_ownership(chat_id, user_id)

            message_response = self.chat_repo.add_message(chat_id, message_data, user_id, sender_type)
            if message_response is None:
                raise EntityNotFoundError("Chat", chat_id)
            return message_response
        except EntityNotFoundError:
            raise
        except Exception as message_addition_exception:
            handle_repository_error("Hinzufügen", "Nachricht", message_addition_exception)

    def get_chat_messages(self, chat_id: UUID, user_id: UUID) -> List[ChatMessageResponseModel] | None:
        """Holt alle Nachrichten eines Chats."""
        try:
            messages = self.chat_repo.get_messages(chat_id, user_id)
            return [ChatMessageResponseModel.convert(message) for message in messages]
        except Exception as messages_retrieval_exception:
            handle_repository_error("Abrufen", "Chat-Nachrichten", messages_retrieval_exception)

    def delete_chat(self, chat_id: UUID, user_id: UUID) -> None:
        """Löscht einen Chat."""
        try:
            success = self.chat_repo.delete_chat(chat_id, user_id)
            if not success:
                raise EntityNotFoundError("Chat", chat_id)
        except EntityNotFoundError:
            raise
        except Exception as chat_deletion_exception:
            handle_repository_error("Löschung", "Chat", chat_deletion_exception)

    def get_chats_with_god(self, god_id: UUID, user_id: UUID) -> List[ChatResponseModel] | None:
        """Holt alle Chats zwischen User und einem spezifischen Gott."""
        self._validate_god_ownership(god_id, user_id)

        try:
            chats = self.chat_repo.get_by_god_id(god_id, user_id)
            return [ChatResponseModel.convert(chat) for chat in chats]
        except Exception as god_chats_retrieval_exception:
            handle_repository_error("Abrufen", f"Chats mit Gott {god_id}", god_chats_retrieval_exception)

    async def generate_god_reply(self, user_id: UUID, chat_id: UUID) -> ChatMessageResponseModel:
        """Generiert eine Gott-Antwort aus dem bestehenden Verlauf und speichert sie.

        :param user_id: ID des Benutzers (Ownership-Check)
        :param chat_id: ID des Chats
        :return: Die gespeicherte Antwortnachricht als ChatMessageResponseModel
        :raises EntityNotFoundError: Wenn Chat nicht existiert oder nicht dem Benutzer gehört
        :raises Exception: Wenn keine LLM-Antwort generiert oder gespeichert werden kann
        """
        chat = self._validate_chat_ownership(chat_id, user_id)
        god = self._validate_god_ownership(chat.god_id, user_id)

        messages = []
        if god:
            messages.append({
                "role": "system",
                "content": f"Du bist {god.name}, ein Gott der {god.mythology} Mythologie. "
                           f"Antworte freundlich, weise und passend zur Persönlichkeit."
            })

        chat_messages = self.chat_repo.get_messages(chat_id, user_id)
        for msg in chat_messages:
            role = "user" if msg.sender_type == "user" else "assistant"
            messages.append({"role": role, "content": msg.content})

        llm_response = await self.llm_service.generate_chat_completion(messages)
        if not llm_response:
            raise Exception("LLM konnte keine Antwort generieren")

        message_data = ChatMessageCreateRequestModel(content=llm_response, sender_type="god")
        saved_message = self.chat_repo.add_message(chat_id, message_data, user_id, sender_type="god")

        if not saved_message:
            raise Exception("Fehler beim Speichern der LLM-Antwort")

        return saved_message
