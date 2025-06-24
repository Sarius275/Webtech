import sys
import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.database import Base, get_db
from backend.main import app
from backend.models.user import get_password_hash

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """
    Fixture, die eine saubere Testdatenbank für jeden Test erstellt.
    """
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """
    Fixture, die einen TestClient mit überschriebener DB-Abhängigkeit erstellt.
    """

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user(db_session):
    """
    Fixture, die einen Testbenutzer in der Datenbank erstellt.
    """
    from backend.models.user import User
    test_username = "testuser"
    test_password_hash = get_password_hash("securePassword123")
    test_user = User(username=test_username, password_hash=test_password_hash)
    db_session.add(test_user)
    db_session.commit()
    db_session.refresh(test_user)
    return test_user


def test_register_user(client):
    """Test der Benutzerregistrierung."""
    user_data = {"username": "newuser", "password": "securePassword123"}

    response = client.post("/auth/register", json=user_data)

    assert response.status_code == 201
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_register_duplicate_user(client, test_user):
    """Test der Registrierung mit einem bereits existierenden Benutzernamen."""
    user_data = {"username": "testuser", "password": "securePassword123"}

    response = client.post("/auth/register", json=user_data)

    assert response.status_code == 409
    assert "username bereits vergeben" in response.json()["detail"].lower()


def test_login_success(client, test_user):
    """Test eines erfolgreichen Logins."""
    login_data = {"username": "testuser", "password": "securePassword123"}

    response = client.post("/auth/login", data=login_data)

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_invalid_credentials(client):
    """Test eines fehlgeschlagenen Logins mit falschen Anmeldeinformationen."""
    login_data = {"username": "nonexistent", "password": "wrongpassword"}

    response = client.post("/auth/login", data=login_data)

    assert response.status_code == 401
    assert "ungültige anmeldeinformationen" in response.json()["detail"].lower()


def test_get_current_user(client, test_user):
    """Test, um den aktuellen Benutzer mit gültigem Token abzurufen."""
    login_data = {"username": "testuser", "password": "securePassword123"}
    login_response = client.post("/auth/login", data=login_data)
    token = login_response.json()["access_token"]

    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["username"] == "testuser"


def test_get_current_user_invalid_token(client):
    """Test, um den aktuellen Benutzer mit ungültigem Token abzurufen."""
    invalid_token = "invalid_token"
    response = client.get("/users/me", headers={"Authorization": f"Bearer {invalid_token}"})
    assert response.status_code == 401
