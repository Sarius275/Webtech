from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional, List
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
        """Stellt sicher, dass nur eine Instanz des ChatRepository existiert."""
        if cls._instance is None:
            cls._instance = super(ChatRepository, cls).__new__(cls)
            cls._instance.__init__(database=database)
        return cls._instance

    def __init__(self, database: DatabaseConnector):
        """Initialisiert das Repository mit der Datenbankverbindung."""
        super().__init__(database)

    @Repository.with_session(
        error_message="Fehler beim Abrufen eines Chats anhand der ID!"
    )
    def get_by_id(self, chat_id: str, session: Session) -> Optional[Chat]:
        """
        Holt einen Chat anhand seiner ID.

        Args:
            chat_id: Die UUID des Chats
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[Chat]: Der gefundene Chat oder None
        """
        return session.query(Chat).filter(Chat.id == chat_id).first()

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Chats eines Benutzers!"
    )
    def get_by_user_id(self, user_id: str, session: Session) -> List[Chat]:
        """
        Holt alle Chats eines Benutzers.

        Args:
            user_id: Die UUID des Benutzers
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            List[Chat]: Liste aller Chats des Benutzers
        """
        return session.query(Chat).filter(Chat.user_id == user_id).order_by(Chat.updated_at.desc()).all()

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Chats für einen Gott!"
    )
    def get_by_god_id(self, god_id: str, user_id: str, session: Session) -> List[Chat]:
        """
        Holt alle Chats zwischen einem Benutzer und einem spezifischen Gott.

        Args:
            god_id: Die UUID des Gottes
            user_id: Die UUID des Benutzers
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            List[Chat]: Liste aller Chats zwischen User und God
        """
        return session.query(Chat).filter(
            Chat.god_id == god_id,
            Chat.user_id == user_id
        ).order_by(Chat.updated_at.desc()).all()

    @Repository.with_session(
        error_message="Fehler beim Erstellen eines neuen Chats!"
    )
    def create_chat(
        self, request_model: ChatCreateRequestModel, user_id: str, session: Session
    ) -> Optional[ChatResponseModel]:
        """
        Erstellt einen neuen Chat.

        Args:
            request_model: Die Daten für den Chat
            user_id: Die UUID des Benutzers, der den Chat erstellt
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[ChatResponseModel]: Der erstellte Chat als Response-Model oder None bei Fehler
        """
        logger.info(f"Erstelle Chat '{request_model.title}' für Benutzer {user_id} mit Gott {request_model.god_id}")

        chat = Chat(
            title=request_model.title,
            user_id=user_id,
            god_id=request_model.god_id
        )

        session.add(chat)
        session.commit()
        session.refresh(chat)

        logger.info(f"Chat '{request_model.title}' erfolgreich erstellt mit ID {chat.id}")
        return ChatResponseModel.convert(chat)

    @Repository.with_session(
        error_message="Fehler beim Hinzufügen einer Nachricht!"
    )
    def add_message(
        self, chat_id: str, request_model: ChatMessageCreateRequestModel,
        user_id: str, sender_type: str, session: Session
    ) -> Optional[ChatMessageResponseModel]:
        """
        Fügt eine neue Nachricht zu einem Chat hinzu.

        Args:
            chat_id: Die UUID des Chats
            request_model: Die Nachrichtendaten
            user_id: Die UUID des Benutzers (für Berechtigung)
            sender_type: "user" oder "god"
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[ChatMessageResponseModel]: Die erstellte Nachricht oder None bei Fehler
        """
        logger.info(f"Füge Nachricht zu Chat {chat_id} hinzu (Sender: {sender_type})")

        chat = session.query(Chat).filter(
            Chat.id == chat_id,
            Chat.user_id == user_id
        ).first()

        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return None

        last_message = session.query(ChatMessage).filter(
            ChatMessage.chat_id == chat_id
        ).order_by(ChatMessage.sequence_number.desc()).first()

        next_sequence = (last_message.sequence_number + 1) if last_message else 1

        message = ChatMessage(
            chat_id=chat_id,
            content=request_model.content,
            sender_type=sender_type,
            sequence_number=next_sequence
        )

        session.add(message)

        chat.updated_at = func.now()
        session.add(chat)

        session.commit()
        session.refresh(message)

        logger.info(f"Nachricht erfolgreich hinzugefügt zu Chat {chat_id}")
        return ChatMessageResponseModel.convert(message)

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Chat-Nachrichten!"
    )
    def get_messages(self, chat_id: str, user_id: str, session: Session) -> List[ChatMessage]:
        """
        Holt alle Nachrichten eines Chats.

        Args:
            chat_id: Die UUID des Chats
            user_id: Die UUID des Benutzers (für Berechtigung)
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            List[ChatMessage]: Liste aller Nachrichten des Chats
        """
        chat = session.query(Chat).filter(
            Chat.id == chat_id,
            Chat.user_id == user_id
        ).first()

        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return []

        return session.query(ChatMessage).filter(
            ChatMessage.chat_id == chat_id
        ).order_by(ChatMessage.sequence_number.asc()).all()

    @Repository.with_session(
        error_message="Fehler beim Löschen eines Chats!",
        exception_return_value=False
    )
    def delete_chat(self, chat_id: str, user_id: str, session: Session) -> bool:
        """
        Löscht einen Chat und alle zugehörigen Nachrichten.

        Args:
            chat_id: Die UUID des zu löschenden Chats
            user_id: Die UUID des Benutzers (für Berechtigung)
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            bool: True, wenn der Chat erfolgreich gelöscht wurde, sonst False
        """
        logger.info(f"Lösche Chat mit ID {chat_id} für Benutzer {user_id}")

        chat = session.query(Chat).filter(
            Chat.id == chat_id,
            Chat.user_id == user_id
        ).first()

        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return False

        chat_title = chat.title
        session.delete(chat)
        session.commit()

        logger.info(f"Chat '{chat_title}' erfolgreich gelöscht")
        return True
