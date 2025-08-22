from sqlalchemy.orm import Session
from sqlalchemy import func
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
    def get_by_id(self, chat_id: UUID, session: Session) -> Optional[Chat]:
        """
        Holt einen Chat anhand seiner ID.

        :param chat_id: Die UUID des Chats
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Der gefundene Chat oder None
        """
        return session.query(Chat).filter(Chat.id == chat_id).first()

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Chats eines Benutzers!"
    )
    def get_by_user_id(self, user_id: UUID, session: Session) -> List[Chat]:
        """
        Holt alle Chats eines Benutzers.

        :param user_id: Die UUID des Benutzers
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Liste aller Chats des Benutzers
        """
        return session.query(Chat).filter(Chat.user_id == str(user_id)).order_by(Chat.updated_at.desc()).all()

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Chats für einen Gott!"
    )
    def get_by_god_id(self, god_id: UUID, user_id: UUID, session: Session) -> List[Chat]:
        """
        Holt alle Chats zwischen einem Benutzer und einem spezifischen Gott.

        :param god_id: Die UUID des Gottes
        :param user_id: Die UUID des Benutzers
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Liste aller Chats zwischen User und God
        """
        return session.query(Chat).filter(
            Chat.god_id == god_id,
            Chat.user_id == user_id
        ).order_by(Chat.updated_at.desc()).all()

    @Repository.with_session(
        error_message="Fehler beim Erstellen eines neuen Chats!"
    )
    def create_chat(
        self, request_model: ChatCreateRequestModel, user_id: UUID, session: Session
    ) -> Optional[ChatResponseModel]:
        """
        Erstellt einen neuen Chat.

        :param request_model: Die Daten für den Chat
        :param user_id: Die UUID des Benutzers, der den Chat erstellt
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Der erstellte Chat als Response-Model oder None bei Fehler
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
        self, chat_id: UUID, request_model: ChatMessageCreateRequestModel,
        user_id: UUID, sender_type: str, session: Session
    ) -> Optional[ChatMessageResponseModel]:
        """
        Fügt eine neue Nachricht zu einem Chat hinzu.

        :param chat_id: Die UUID des Chats
        :param request_model: Die Nachrichtendaten
        :param user_id: Die UUID des Benutzers (für Berechtigung)
        :param sender_type: "user" oder "god"
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Die erstellte Nachricht oder None bei Fehler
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
    def get_messages(self, chat_id: UUID, user_id: UUID, session: Session) -> List[ChatMessage]:
        """
        Holt alle Nachrichten eines Chats.

        :param chat_id: Die UUID des Chats
        :param user_id: Die UUID des Benutzers (für Berechtigung)
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Liste aller Nachrichten des Chats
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
    def delete_chat(self, chat_id: UUID, user_id: UUID, session: Session) -> bool:
        """
        Löscht einen Chat und alle zugehörigen Nachrichten.

        :param chat_id: Die UUID des zu löschenden Chats
        :param user_id: Die UUID des Benutzers (für Berechtigung)
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: True, wenn der Chat erfolgreich gelöscht wurde, sonst False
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
