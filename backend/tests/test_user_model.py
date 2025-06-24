import sys
import os
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.models.user import (
    User, UserCreate, UserResponse, Token, TokenData,
    get_password_hash, verify_password, create_access_token,
    SECRET_KEY, ALGORITHM
)


def test_password_hashing():
    """Test, ob Passwort-Hashing und -Verifizierung korrekt funktionieren."""
    test_password = "sicheresPasswort123"

    password_hash = get_password_hash(test_password)
    is_valid = verify_password(test_password, password_hash)
    is_invalid = verify_password("falsches_passwort", password_hash)

    assert test_password != password_hash, "Passwort sollte gehasht werden"
    assert is_valid, "Passwortverifizierung sollte mit korrektem Passwort erfolgreich sein"
    assert not is_invalid, "Passwortverifizierung sollte mit falschem Passwort fehlschlagen"


def test_token_creation():
    """Test, ob JWT-Token korrekt erstellt werden."""
    test_data = {"sub": "testuser"}
    expires_delta = timedelta(minutes=15)

    token = create_access_token(test_data, expires_delta)

    assert isinstance(token, str), "Token sollte ein String sein"
    assert len(token) > 0, "Token sollte nicht leer sein"


def test_user_model_properties():
    """Test der Eigenschaften des User-Modells."""
    user = User(id=1, username="testuser", password_hash="hash", is_active=True)

    assert user.is_authenticated, "Aktiver Benutzer sollte authentifiziert sein"

    user.is_active = False
    assert not user.is_authenticated, "Inaktiver Benutzer sollte nicht authentifiziert sein"


def test_user_create_schema_validation():
    """Test der Validierung des UserCreate-Schemas."""
    valid_user = UserCreate(username="testuser", password="securePassword123")

    assert valid_user.username == "testuser", "Username sollte korrekt gesetzt sein"
    assert valid_user.password == "securePassword123", "Passwort sollte korrekt gesetzt sein"


def test_user_create_schema_validation_failed():
    """Test, ob die Validierung bei ungültigen Daten fehlschlägt."""
    with pytest.raises(Exception):
        UserCreate(username="ab", password="securePassword123")

    with pytest.raises(Exception):
        UserCreate(username="testuser", password="short")
