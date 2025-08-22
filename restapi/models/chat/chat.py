import uuid
from uuid import UUID
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from restapi.repositories.base import Base
from typing import Dict, Any


class Chat(Base):
    """ORM Chat Model Class - Repräsentiert eine Chat-Sitzung zwischen User und God"""
    __tablename__ = "chats"

    id: UUID = Column(String(36), primary_key=True, default=lambda: uuid.uuid4())
    title = Column(String(200), nullable=False)

    user_id: UUID = Column(String(36), ForeignKey("users.id"), nullable=False)
    god_id: UUID = Column(String(36), ForeignKey("gods.id"), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User", back_populates="chats")
    god = relationship("God", back_populates="chats")
    messages = relationship("ChatMessage", back_populates="chat", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        """
        Konvertiert die Chat-Entity zu einem Dictionary.

        Returns:
            Dict[str, Any]: Dictionary-Repräsentation des Chats
        """
        return {
            "id": self.id,
            "title": self.title,
            "user_id": self.user_id,
            "god_id": self.god_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "message_count": len(self.messages) if self.messages else 0
        }


class ChatMessage(Base):
    """ORM ChatMessage Model Class - Repräsentiert eine einzelne Nachricht in einem Chat"""
    __tablename__ = "chat_messages"

    id: UUID = Column(String(36), primary_key=True, default=lambda: uuid.uuid4())
    chat_id: UUID = Column(String(36), ForeignKey("chats.id"), nullable=False)
    content = Column(Text, nullable=False)
    sender_type = Column(String(10), nullable=False)
    sequence_number = Column(Integer, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    chat = relationship("Chat", back_populates="messages")

    def to_dict(self) -> Dict[str, Any]:
        """
        Konvertiert die ChatMessage-Entity zu einem Dictionary.

        Returns:
            Dict[str, Any]: Dictionary-Repräsentation der Nachricht
        """
        return {
            "id": self.id,
            "chat_id": self.chat_id,
            "content": self.content,
            "sender_type": self.sender_type,
            "sequence_number": self.sequence_number,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
