from typing import List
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


class ChatService:
    """Service für Chat-Logik und Interaktionen.

    Warum/Wofür:
    - Validiert Besitzrechte (User kann nur mit eigenen Göttern chatten)
    - Kapselt Repository-Aufrufe und Fehlerabbildung
    - Erleichtert Tests (keine HTTP-spezifische Logik im Service)
    """

    def __init__(self, chat_repository: ChatRepository, god_repository: GodRepository = None):
        self.chat_repo = chat_repository
        self.god_repo = god_repository

    def create_chat(self, chat_data: ChatCreateRequestModel, user_id: str) -> ChatResponseModel | None:
        """
        Erstellt einen neuen Chat mit Validierung.

        Warum: Verhindert Chaterstellung mit nicht-berechtigten Göttern und liefert konsistente Fehler.

        Args:
            chat_data: Die Chat-Daten
            user_id: ID des Users

        Returns:
            ChatResponseModel: Der erstellte Chat

        Raises:
            EntityNotFoundError: Wenn der Gott nicht gefunden oder keine Berechtigung besteht
            ValidationError: Wenn die Validierung fehlschlägt
        """
        if self.god_repo:
            god = self.god_repo.get_by_id(chat_data.god_id)
            if not god or god.user_id != user_id:
                raise EntityNotFoundError("Gott", chat_data.god_id)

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

    def get_user_chats(self, user_id: str) -> List[ChatResponseModel] | None:
        """Holt alle Chats eines Users.

        Wofür: Liefert Listenansicht ohne zusätzliche Transformationslogik.
        """
        try:
            chats = self.chat_repo.get_by_user_id(user_id)
            return [ChatResponseModel.convert(chat) for chat in chats]
        except Exception as chats_retrieval_exception:
            handle_repository_error("Abrufen", "Chats", chats_retrieval_exception)

    def get_chat_by_id(self, chat_id: str, user_id: str, include_messages: bool = False) -> ChatResponseModel | None:
        """
        Holt einen spezifischen Chat.

        Warum: Stellt sicher, dass nur der Besitzer zugreifen kann; optional inkl. Nachrichten.

        Raises:
            EntityNotFoundError: Wenn Chat nicht gefunden oder keine Berechtigung
        """
        try:
            chat = self.chat_repo.get_by_id(chat_id)
            if not chat or chat.user_id != user_id:
                raise EntityNotFoundError("Chat", chat_id)
            return ChatResponseModel.convert(chat, include_messages=include_messages)
        except EntityNotFoundError:
            raise
        except Exception as chat_retrieval_exception:
            handle_repository_error("Abrufen", "Chat", chat_retrieval_exception)

    def add_message(
        self, chat_id: str, message_data: ChatMessageCreateRequestModel,
        user_id: str, sender_type: str = "user"
    ) -> ChatMessageResponseModel | None:
        """
        Fügt eine Nachricht zu einem Chat hinzu.

        Args:
            chat_id: ID des Chats
            message_data: Die Nachrichtendaten
            user_id: ID des Users (für Berechtigung)
            sender_type: "user" oder "god"

        Returns:
            ChatMessageResponseModel: Die erstellte Nachricht

        Raises:
            EntityNotFoundError: Wenn Chat nicht gefunden oder keine Berechtigung
        """
        try:
            message_response = self.chat_repo.add_message(chat_id, message_data, user_id, sender_type)
            if message_response is None:
                raise EntityNotFoundError("Chat", chat_id)
            return message_response
        except EntityNotFoundError:
            raise
        except Exception as message_addition_exception:
            handle_repository_error("Hinzufügen", "Nachricht", message_addition_exception)

    def get_chat_messages(self, chat_id: str, user_id: str) -> List[ChatMessageResponseModel] | None:
        """Holt alle Nachrichten eines Chats.

        Wofür: API-nahe Transformation ohne Business-Logik.
        """
        try:
            messages = self.chat_repo.get_messages(chat_id, user_id)
            return [ChatMessageResponseModel.convert(message) for message in messages]
        except Exception as messages_retrieval_exception:
            handle_repository_error("Abrufen", "Chat-Nachrichten", messages_retrieval_exception)

    def delete_chat(self, chat_id: str, user_id: str) -> None:
        """Löscht einen Chat.

        Wofür: Durchsetzung von Ownership und konsistente Fehlerbehandlung.
        """
        try:
            success = self.chat_repo.delete_chat(chat_id, user_id)
            if not success:
                raise EntityNotFoundError("Chat", chat_id)
        except EntityNotFoundError:
            raise
        except Exception as chat_deletion_exception:
            handle_repository_error("Löschung", "Chat", chat_deletion_exception)

    def get_chats_with_god(self, god_id: str, user_id: str) -> List[ChatResponseModel] | None:
        """Holt alle Chats zwischen User und einem spezifischen Gott.

        Warum: Entlastet Client von Filterlogik und wahrt Besitzrechte.
        """
        if self.god_repo:
            god = self.god_repo.get_by_id(god_id)
            if not god or god.user_id != user_id:
                raise EntityNotFoundError("Gott", god_id)

        try:
            chats = self.chat_repo.get_by_god_id(god_id, user_id)
            return [ChatResponseModel.convert(chat) for chat in chats]
        except Exception as god_chats_retrieval_exception:
            handle_repository_error("Abrufen", f"Chats mit Gott {god_id}", god_chats_retrieval_exception)
