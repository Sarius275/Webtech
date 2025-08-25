from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID
from loguru import logger

from restapi.models.chat import (
    ChatCreateRequestModel,
    ChatMessageCreateRequestModel,
    ChatResponseModel,
    ChatMessageResponseModel
)
from restapi.models.chat.chat import Chat, ChatMessage
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class ChatRepository(Repository):
    """Repository zur Verwaltung von Chats in der Datenbank."""

    _instance = None

    def __new__(cls, database: DatabaseConnector):
        """Singleton-Instanz für ChatRepository."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._database = database
        return cls._instance

    @Repository.with_session(error_message="Fehler beim Abrufen eines Chats anhand der ID!")
    def get_by_id(self, chat_id: UUID, session: Session) -> Optional[ChatResponseModel]:
        """
        Holt einen Chat anhand seiner UUID.

        Args:
            chat_id (UUID): UUID des Chats
            session (Session): Datenbanksitzung

        Returns:
            Optional[ChatResponseModel]: Gefundener Chat oder None
        """
        chat = session.query(Chat).filter(Chat.id == str(chat_id)).first()
        return ChatResponseModel.convert(chat) if chat else None

    @Repository.with_session(error_message="Fehler beim Abrufen von Chats eines Benutzers!")
    def get_by_user_id(self, user_id: UUID, session: Session) -> List[ChatResponseModel]:
        """
        Holt alle Chats eines Benutzers, sortiert nach Aktualisierungszeit.

        Args:
            user_id (UUID): UUID des Benutzers
            session (Session): Datenbanksitzung

        Returns:
            List[ChatResponseModel]: Liste aller Chats
        """
        chats = session.query(Chat).filter(Chat.user_id == str(user_id)).order_by(Chat.updated_at.desc()).all()
        return [ChatResponseModel.convert(chat) for chat in chats]

    @Repository.with_session(error_message="Fehler beim Abrufen von Chats für einen Gott!")
    def get_by_god_id(self, god_id: UUID, user_id: UUID, session: Session) -> List[ChatResponseModel]:
        """
        Holt alle Chats zwischen einem Benutzer und einem spezifischen Gott.

        Args:
            god_id (UUID): UUID des Gottes
            user_id (UUID): UUID des Benutzers
            session (Session): Datenbanksitzung

        Returns:
            List[ChatResponseModel]: Liste der Chats
        """
        chats = session.query(Chat).filter(
            Chat.god_id == str(god_id),
            Chat.user_id == str(user_id)
        ).order_by(Chat.updated_at.desc()).all()
        return [ChatResponseModel.convert(chat) for chat in chats]

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Chats!")
    def create_chat(self, request_model: ChatCreateRequestModel, user_id: UUID, session: Session) -> Optional[ChatResponseModel]:
        """
        Erstellt einen neuen Chat.

        Args:
            request_model (ChatCreateRequestModel): Chat-Daten
            user_id (UUID): UUID des Benutzers, der den Chat erstellt
            session (Session): Datenbanksitzung

        Returns:
            Optional[ChatResponseModel]: Erstellter Chat oder None bei Fehler
        """
        logger.info(f"Erstelle Chat '{request_model.title}' für Benutzer {user_id} mit Gott {request_model.god_id}")

        chat = Chat(
            title=request_model.title,
            user_id=str(user_id),
            god_id=str(request_model.god_id)
        )
        session.add(chat)
        session.commit()
        session.refresh(chat)

        logger.info(f"Chat '{request_model.title}' erfolgreich erstellt mit ID {chat.id}")
        return ChatResponseModel.convert(chat)

    @Repository.with_session(error_message="Fehler beim Hinzufügen einer Nachricht!")
    def add_message(self, chat_id: UUID, request_model: ChatMessageCreateRequestModel,
                    user_id: UUID, sender_type: str, session: Session) -> Optional[ChatMessageResponseModel]:
        """
        Fügt eine neue Nachricht zu einem Chat hinzu.

        Args:
            chat_id (UUID): UUID des Chats
            request_model (ChatMessageCreateRequestModel): Nachrichtendaten
            user_id (UUID): UUID des Benutzers
            sender_type (str): 'user' oder 'god'
            session (Session): Datenbanksitzung

        Returns:
            Optional[ChatMessageResponseModel]: Erstellte Nachricht oder None
        """
        logger.info(f"Füge Nachricht zu Chat-ID {chat_id} hinzu (Sender: {sender_type})")

        chat = session.query(Chat).filter(
            Chat.id == str(chat_id),
            Chat.user_id == str(user_id)
        ).first()

        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return None

        last_message = session.query(ChatMessage).filter(
            ChatMessage.chat_id == str(chat_id)
        ).order_by(ChatMessage.sequence_number.desc()).first()
        next_sequence = (last_message.sequence_number + 1) if last_message else 1

        message = ChatMessage(
            chat_id=str(chat_id),
            content=request_model.content,
            sender_type=sender_type,
            sequence_number=next_sequence
        )
        session.add(message)
        chat.updated_at = func.now()
        session.commit()
        session.refresh(message)

        logger.info(f"Nachricht erfolgreich hinzugefügt zu Chat-ID {chat_id}")
        return ChatMessageResponseModel.convert(message)

    @Repository.with_session(error_message="Fehler beim Abrufen von Chat-Nachrichten!")
    def get_messages(self, chat_id: UUID, user_id: UUID, session: Session) -> List[ChatMessageResponseModel]:
        """
        Holt alle Nachrichten eines Chats, sortiert nach Reihenfolge.

        Args:
            chat_id (UUID): UUID des Chats
            user_id (UUID): UUID des Benutzers
            session (Session): Datenbanksitzung

        Returns:
            List[ChatMessageResponseModel]: Liste aller Chat-Nachrichten
        """
        chat = session.query(Chat).filter(
            Chat.id == str(chat_id),
            Chat.user_id == str(user_id)
        ).first()

        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return []

        messages = session.query(ChatMessage).filter(ChatMessage.chat_id == str(chat_id)).order_by(ChatMessage.sequence_number.asc()).all()
        return [ChatMessageResponseModel.convert(msg) for msg in messages]

    @Repository.with_session(error_message="Fehler beim Löschen eines Chats!", exception_return_value=False)
    def delete_chat(self, chat_id: UUID, user_id: UUID, session: Session) -> bool:
        """
        Löscht einen Chat inklusive aller Nachrichten.

        Args:
            chat_id (UUID): UUID des zu löschenden Chats
            user_id (UUID): UUID des Benutzers
            session (Session): Datenbanksitzung

        Returns:
            bool: True bei erfolgreicher Löschung, sonst False
        """
        logger.info(f"Lösche Chat-ID {chat_id} für Benutzer {user_id}")

        chat = session.query(Chat).filter(
            Chat.id == str(chat_id),
            Chat.user_id == str(user_id)
        ).first()

        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return False

        session.delete(chat)
        session.commit()

        logger.info(f"Chat '{chat.title}' erfolgreich gelöscht")
        return True
