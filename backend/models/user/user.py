import uuid
from sqlalchemy import Column, String, Boolean, DateTime, event
from sqlalchemy.sql import func
from passlib.context import CryptContext
from backend.repositories.base import Base
from datetime import datetime, timedelta
import datetime as dt
from typing import Dict, Any, Optional
from jose import jwt, JWTError
from backend.settings import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class User(Base):
    """ORM User Model Class"""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, index=True, nullable=False)
    password = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def is_authenticated(self):
        """Prüft, ob der Benutzer authentifiziert ist."""
        return self.is_active


@event.listens_for(User, "before_insert")
def hash_password_on_insert(mapper, connection, target):
    """Hash das Passwort automatisch vor dem Einfügen."""
    if hasattr(target, "password"):
        target.password = pwd_context.hash(target.password)
        delattr(target, "password")


@event.listens_for(User, "before_update")
def hash_password_on_update(mapper, connection, target):
    """Hash das Passwort automatisch vor dem Update, falls es geändert wurde."""
    if hasattr(target, "password"):
        target.password = pwd_context.hash(target.password)
        delattr(target, "password")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Überprüft, ob ein Klartextpasswort mit dem gespeicherten Hash übereinstimmt.

    Args:
        plain_password: Das zu prüfende Klartextpasswort
        hashed_password: Der gespeicherte Password-Hash

    Returns:
        bool: True, wenn das Passwort korrekt ist, sonst False
    """
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Erstellt einen sicheren Hash für ein Passwort.

    Args:
        password: Das zu hashende Passwort

    Returns:
        str: Der erzeugte Password-Hash
    """
    return pwd_context.hash(password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Erstellt ein JWT-Token für einen Benutzer.

    Args:
        data: Die Daten, die im Token kodiert werden sollen
        expires_delta: Optionale Gültigkeitsdauer; falls None, wird der Standardwert verwendet

    Returns:
        str: Das kodierte JWT-Token
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(dt.timezone.utc) + expires_delta
    else:
        expire = datetime.now(dt.timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Dict[str, Any]:
    """
    Dekodiert ein JWT-Token und gibt die darin enthaltenen Daten zurück.

    Args:
        token: Das zu dekodierende JWT-Token

    Returns:
        Dict[str, Any]: Die im Token enthaltenen Daten

    Raises:
        JWTError: Wenn das Token ungültig ist oder nicht dekodiert werden kann
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        raise JWTError("Token konnte nicht verifiziert werden")


class TokenData:
    """
    Datenklasse für entschlüsselte Token-Daten.
    """
    def __init__(self, username: Optional[str] = None, exp: Optional[datetime] = None):
        self.username = username
        self.exp = exp
