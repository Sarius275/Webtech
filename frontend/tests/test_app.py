import sys
import os
import pytest
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

sys.modules['config'] = MagicMock()
sys.modules['config'].API_BASE_URL = "http://localhost:8000"
sys.modules['config'].SESSION_KEYS = {
    "USER_TOKEN": "user_token",
    "SHOW_HOW_TO": "show_how_to",
    "SELECTED_GOD": "selected_god",
    "CREATION_MODE": "creation_mode",
    "CREATION_STEP": "creation_step"
}
sys.modules['config'].LOGGING_CONFIG = {
    "frontend": {
        "log_file": "test_logs.log",
        "rotation": "1 MB",
        "level": "INFO"
    }
}
sys.modules['config'].MYTHOLOGIES = ["Greek", "Norse", "Egyptian"]
sys.modules['config'].get_kubernetes_config = MagicMock(return_value={})


@pytest.fixture
def frontend_module():
    """
    Fixture, die das Frontend-Modul mit gemockten Abhängigkeiten importiert.
    """
    sys.modules['streamlit'] = MagicMock()

    with patch('streamlit.session_state', {}):
        import frontend.app as frontend_app
        yield frontend_app


def test_authenticate_user_success(frontend_module):
    """Test eines erfolgreichen Logins."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"access_token": "fake_token"}

    with patch('requests.post', return_value=mock_response):
        token = frontend_module.authenticate_user("testuser", "password123")

    assert token == "fake_token"


def test_authenticate_user_failure(frontend_module):
    """Test eines fehlgeschlagenen Logins."""
    mock_response = MagicMock()
    mock_response.status_code = 401

    with patch('requests.post', return_value=mock_response):
        token = frontend_module.authenticate_user("testuser", "wrong_password")

    assert token is None


def test_register_user_success(frontend_module):
    """Test einer erfolgreichen Registrierung."""
    mock_register_response = MagicMock()
    mock_register_response.status_code = 201

    mock_auth_response = MagicMock()
    mock_auth_response.status_code = 200
    mock_auth_response.json.return_value = {"access_token": "new_user_token"}

    with patch('requests.post', side_effect=[mock_register_response, mock_auth_response]):
        token = frontend_module.register_user("newuser", "password123")

    assert token == "new_user_token"


def test_register_user_duplicate(frontend_module):
    """Test einer fehlgeschlagenen Registrierung wegen duplizierten Benutzernamens."""
    mock_response = MagicMock()
    mock_response.status_code = 409

    with patch('requests.post', return_value=mock_response):
        token = frontend_module.register_user("existing_user", "password123")

    assert token is None


def test_register_user_server_error(frontend_module):
    """Test einer fehlgeschlagenen Registrierung wegen Serverfehler."""
    mock_response = MagicMock()
    mock_response.status_code = 500

    with patch('requests.post', return_value=mock_response):
        token = frontend_module.register_user("newuser", "password123")

    assert token is None
