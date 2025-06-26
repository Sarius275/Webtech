import sys
import os
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Erstelle ein Mock für User mit den benötigten Attributen
mock_user_class = MagicMock()
# Die username-Eigenschaft für die Filter-Abfrage hinzufügen
mock_user_class.username = MagicMock()

mock_engine = MagicMock()
mock_base = MagicMock()
mock_base.metadata = MagicMock()
mock_db = MagicMock()

with patch('backend.database.engine', mock_engine), \
     patch('backend.database.Base', mock_base), \
     patch('backend.database.Base.metadata.create_all'), \
     patch('backend.models.user.User', mock_user_class):
    from backend.main import app
    from backend.database import get_db


@pytest.fixture(scope="function")
def client():
    """
    Fixture, die einen TestClient mit gemockter DB-Abhängigkeit erstellt.
    """
    # DB-Dependency überschreiben
    def override_get_db():
        try:
            yield mock_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client, mock_db  # Beide Objekte zurückgeben
    app.dependency_overrides.clear()


def test_read_main(client):
    """Test für den Hauptendpunkt."""
    test_client, _ = client
    response = test_client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_register_user(client):
    """Test für die Benutzerregistrierung."""
    test_client, mock_db = client

    # Mock für add und commit konfigurieren
    mock_db.add.return_value = None
    mock_db.commit.return_value = None
    mock_db.refresh.return_value = None

    # Mock für query.filter.first, um zu prüfen, ob ein Benutzer bereits existiert
    mock_db.query.return_value.filter.return_value.first.return_value = None

    user_data = {
        "username": "testuser",
        "password": "securepass123",
        "email": "test@example.com"
    }

    response = test_client.post("/auth/register", json=user_data)
    assert response.status_code == 201
    assert "id" in response.json()
    assert response.json().get("username") == "testuser"


def test_login_user(client):
    """Test für den Login-Endpunkt."""
    test_client, mock_db = client

    # Mock für den Benutzer in der Datenbank
    mock_user = MagicMock()
    mock_user.username = "testuser"
    mock_user.is_authenticated = True
    mock_db.query.return_value.filter.return_value.first.return_value = mock_user

    # Mock für verify_password
    with patch("backend.models.user.verify_password", return_value=True):
        form_data = {
            "username": "testuser",
            "password": "securepass123"
        }

        response = test_client.post("/auth/login", data=form_data)
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert response.json().get("token_type") == "bearer"


def test_get_current_user(client):
    """Test für den Endpunkt zum Abrufen des aktuellen Benutzers."""
    test_client, mock_db = client

    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.username = "testuser"
    mock_user.email = "test@example.com"

    mock_db.query.return_value.filter.return_value.first.return_value = mock_user

    with patch("backend.models.user.create_access_token", return_value="test-token"):
        form_data = {
            "username": "testuser",
            "password": "securepass123"
        }

        with patch("backend.models.user.verify_password", return_value=True):
            login_response = test_client.post("/auth/login", data=form_data)
            token = login_response.json().get("access_token")

            headers = {"Authorization": f"Bearer {token}"}
            with patch("backend.models.user.jwt.decode", return_value={"sub": "testuser"}):
                response = test_client.get("/users/me", headers=headers)
                assert response.status_code == 200
                assert response.json().get("username") == "testuser"
