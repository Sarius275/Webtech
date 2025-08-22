import uuid
from uuid import UUID
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from restapi.repositories.base import Base
from typing import Dict, Any


class God(Base):
    """ORM God Model Class - Repräsentiert einen fiktiven mythologischen Gott"""
    __tablename__ = "gods"

    id: UUID = Column(String(36), primary_key=True, default=lambda: uuid.uuid4())
    name = Column(String(100), nullable=False, index=True)
    mythology = Column(String(50), nullable=False)
    domain = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    personality = Column(Text, nullable=True)
    appearance = Column(Text, nullable=True)
    powers = Column(Text, nullable=True)
    background_story = Column(Text, nullable=True)

    user_id: UUID = Column(String(36), ForeignKey("users.id"), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    user = relationship("User", back_populates="gods")
    chats = relationship("Chat", back_populates="god", cascade="all, delete-orphan")

    def to_dict(self) -> Dict[str, Any]:
        """
        Konvertiert die God-Entity zu einem Dictionary.

        Returns:
            Dict[str, Any]: Dictionary-Repräsentation des Gottes
        """
        return {
            "id": self.id,
            "name": self.name,
            "mythology": self.mythology,
            "domain": self.domain,
            "description": self.description,
            "personality": self.personality,
            "appearance": self.appearance,
            "powers": self.powers,
            "background_story": self.background_story,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    def get_full_description(self) -> str:
        """
        Erstellt eine vollständige Beschreibung des Gottes für LLM-Interaktionen.

        Returns:
            str: Vollständige Beschreibung des Gottes
        """
        parts = [
            f"Name: {self.name}",
            f"Mythologie: {self.mythology}",
            f"Zuständigkeitsbereich: {self.domain}"
        ]

        if self.description:
            parts.append(f"Beschreibung: {self.description}")
        if self.personality:
            parts.append(f"Persönlichkeit: {self.personality}")
        if self.appearance:
            parts.append(f"Aussehen: {self.appearance}")
        if self.powers:
            parts.append(f"Kräfte: {self.powers}")
        if self.background_story:
            parts.append(f"Geschichte: {self.background_story}")

        return "\n".join(parts)
