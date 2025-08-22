"""
Response-Model für Chat-Informationen.
"""
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional, List


class ChatMessageResponseModel(BaseModel):
    """Response-Model für Chat-Nachrichten"""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    chat_id: UUID
    content: str = Field(..., serialization_alias="messages")
    sender_type: str
    sequence_number: int
    created_at: datetime

    @classmethod
    def convert(cls, message):
        """
        Konvertiert eine ChatMessage-Entity zu einem Response-Model.

        Args:
            message: Die ChatMessage-Entity aus der Datenbank

        Returns:
            ChatMessageResponseModel: Das konvertierte Response-Model
        """
        return cls.model_validate(message)


class ChatResponseModel(BaseModel):
    """Response-Model für Chat-Informationen"""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    user_id: UUID
    god_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None
    message_count: Optional[int] = 0
    messages: Optional[List[ChatMessageResponseModel]] = None

    @classmethod
    def convert(cls, chat, include_messages: bool = False):
        """
        Konvertiert eine Chat-Entity zu einem Response-Model.

        Args:
            chat: Die Chat-Entity aus der Datenbank
            include_messages: Ob Nachrichten eingeschlossen werden sollen

        Returns:
            ChatResponseModel: Das konvertierte Response-Model
        """
        data = cls.model_validate(chat)
        if include_messages and hasattr(chat, 'messages') and chat.messages:
            data.messages = [ChatMessageResponseModel.convert(msg) for msg in chat.messages]
            data.message_count = len(chat.messages)
        return data
