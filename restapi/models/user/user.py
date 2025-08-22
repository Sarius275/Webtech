import uuid
from uuid import UUID
from sqlalchemy import Column, String, Boolean, DateTime, event
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from passlib.context import CryptContext
from restapi.repositories.base import Base
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from jose import jwt
from restapi.settings import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class User(Base):
    """ORM User Model Class"""
    __tablename__ = "users"

    id: UUID = Column(String(36), primary_key=True, default=lambda: uuid.uuid4())
    username = Column(String(50), unique=True, index=True, nullable=False)
    password = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    gods = relationship("God", back_populates="user", cascade="all, delete-orphan")
    chats = relationship("Chat", back_populates="user", cascade="all, delete-orphan")

    @property
    def is_authenticated(self):
        """Prüft, ob der Benutzer authentifiziert ist."""
        return self.is_active

    def verify_password(self, plain_password: str) -> bool:
        """
        Überprüft, ob ein Klartextpasswort mit dem gespeicherten Hash übereinstimmt.

        Args:
            plain_password: Das zu überprüfende Klartextpasswort

        Returns:
            bool: True wenn das Passwort korrekt ist, sonst False
        """
        return pwd_context.verify(plain_password, self.password)

    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """
        Erstellt ein JWT-Access-Token für den Benutzer.

        Args:
            data: Die Daten, die in das Token eingebettet werden sollen
            expires_delta: Optional - Gültigkeitsdauer des Tokens

        Returns:
            str: Das kodierte JWT-Token
        """
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.now() + expires_delta
        else:
            expire = datetime.now() + timedelta(minutes=15)

        to_encode.update({"exp": expire, "user_id": self.id})
        encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        return encoded_jwt


@event.listens_for(User, "before_insert")
def hash_password_on_insert(mapper, connection, target):
    """Hash das Passwort automatisch vor dem Einfügen."""
    if hasattr(target, "password") and target.password:
        if not target.password.startswith("$2b$"):
            target.password = pwd_context.hash(target.password)


@event.listens_for(User, "before_update")
def hash_password_on_update(mapper, connection, target):
    """Hash das Passwort automatisch vor dem Update, falls es geändert wurde."""
    if hasattr(target, "password") and target.password:
        if not target.password.startswith("$2b$"):
            target.password = pwd_context.hash(target.password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Standalone-Funktion zur Passwort-Verifikation.

    Args:
        plain_password: Das Klartextpasswort
        hashed_password: Das gehashte Passwort

    Returns:
        bool: True wenn das Passwort korrekt ist, sonst False
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Standalone-Funktion zum Hashen von Passwörtern.

    Args:
        password: Das zu hashende Passwort

    Returns:
        str: Das gehashte Passwort
    """
    return pwd_context.hash(password)
