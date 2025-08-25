from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import func
from loguru import logger

from restapi.models.chat import (
    ChatCreateRequestModel,
    ChatMessageCreateRequestModel,
    ChatResponseModel,
    ChatMessageResponseModel,
)
from restapi.models.chat.chat import Chat, ChatMessage
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class ChatRepository(Repository):
    """Repository zur Verwaltung von Chats in der Datenbank."""

    def __init__(self, database: DatabaseConnector):
        """
        Initialisiert das Repository mit einem Datenbank-Connector.

        Args:
            database (DatabaseConnector): Datenbank-Connector
        """
        self._database = database

    @Repository.with_session(error_message="Fehler beim Abrufen eines Chats anhand der ID!")
    def get_by_id(self, chat_id: UUID, session: Session) -> Optional[ChatResponseModel]:
        chat = session.query(Chat).filter(Chat.id == str(chat_id)).first()
        return ChatResponseModel.convert(chat) if chat else None

    @Repository.with_session(error_message="Fehler beim Abrufen von Chats eines Benutzers!")
    def get_by_user_id(self, user_id: UUID, session: Session) -> List[ChatResponseModel]:
        chats = session.query(Chat).filter(Chat.user_id == str(user_id)).order_by(Chat.updated_at.desc()).all()
        return [ChatResponseModel.convert(chat) for chat in chats]

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Chats!")
    def create_chat(self, request_model: ChatCreateRequestModel, user_id: UUID, session: Session) -> Optional[ChatResponseModel]:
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
    def add_message(self, chat_id: UUID, request_model: ChatMessageCreateRequestModel, user_id: UUID, sender_type: str, session: Session) -> Optional[ChatMessageResponseModel]:
        logger.info(f"Füge Nachricht zu Chat-ID {chat_id} hinzu (Sender: {sender_type})")

        chat = session.query(Chat).filter(Chat.id == str(chat_id), Chat.user_id == str(user_id)).first()
        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return None

        last_message = session.query(ChatMessage).filter(ChatMessage.chat_id == str(chat_id)).order_by(ChatMessage.sequence_number.desc()).first()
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
        chat = session.query(Chat).filter(Chat.id == str(chat_id), Chat.user_id == str(user_id)).first()
        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return []

        messages = session.query(ChatMessage).filter(ChatMessage.chat_id == str(chat_id)).order_by(ChatMessage.sequence_number.asc()).all()
        return [ChatMessageResponseModel.convert(msg) for msg in messages]

    @Repository.with_session(error_message="Fehler beim Löschen eines Chats!", exception_return_value=False)
    def delete_chat(self, chat_id: UUID, user_id: UUID, session: Session) -> bool:
        logger.info(f"Lösche Chat-ID {chat_id} für Benutzer {user_id}")

        chat = session.query(Chat).filter(Chat.id == str(chat_id), Chat.user_id == str(user_id)).first()
        if not chat:
            logger.warning(f"Chat mit ID {chat_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return False

        session.delete(chat)
        session.commit()
        logger.info(f"Chat '{chat.title}' erfolgreich gelöscht")
        return True
