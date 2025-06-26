"""
Benutzermodell und Authentifizierungsfunktionen für das Theogony-Backend.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from passlib.context import CryptContext
from backend.database import Base
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt, JWTError
import os
import sys

# Hauptverzeichnis zum Pfad hinzufügen, um den Import aus dem Hauptverzeichnis zu ermöglichen
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Passwort-Kontext für Hashing und Verifizierung
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT-Token-Einstellungen
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "geheim123")  # In Produktion durch sicheren Wert ersetzen!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # Eine Woche

# SQLAlchemy-Modell für den Benutzer
class User(Base):
    """
    SQLAlchemy-Modell für die Benutzertabelle in der Datenbank.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def is_authenticated(self):
        return True if self.is_active else False


# Pydantic-Modelle für Request-Validierung und Response-Serialisierung
class UserCreate(BaseModel):
    """
    Schema für die Benutzerregistrierung.
    """
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=100)


class UserResponse(BaseModel):
    """
    Schema für die Benutzerantwort bei API-Anfragen.
    """
    id: int
    username: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """
    Schema für die JWT-Token-Antwort.
    """
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """
    Schema für die in einem JWT-Token enthaltenen Daten.
    """
    username: Optional[str] = None
    exp: Optional[datetime] = None


# Authentifizierungsfunktionen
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
        expire = datetime.now(datetime.timezone.utc) + expires_delta
    else:
        expire = datetime.now(datetime.timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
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
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise JWTError("Token konnte nicht verifiziert werden")
