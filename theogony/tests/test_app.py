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
    "CREATION_STEP": "creation_step",
    "CHAT_HISTORY": "chat_history"
}
sys.modules['config'].LOGGING_CONFIG = {
    "theogony": {
        "log_file": "test_logs.log",
        "rotation": "1 MB",
        "level": "INFO"
    }
}
sys.modules['config'].MYTHOLOGIES = ["Greek", "Norse", "Egyptian"]
sys.modules['config'].get_kubernetes_config = MagicMock(return_value={})

mock_response = MagicMock()
mock_response.status_code = 200
mock_response.json.return_value = {"access_token": "fake_token"}
requests_mock = MagicMock()
requests_mock.post.return_value = mock_response
sys.modules['requests'] = requests_mock

streamlit_mock = MagicMock()
streamlit_mock.session_state = {}

tab_mock1 = MagicMock()
tab_mock2 = MagicMock()
streamlit_mock.tabs.return_value = [tab_mock1, tab_mock2]

streamlit_mock.text_input.return_value = "test_value"

expander_mock = MagicMock()
expander_mock.__enter__ = MagicMock(return_value=expander_mock)
expander_mock.__exit__ = MagicMock(return_value=None)
streamlit_mock.expander.return_value = expander_mock

streamlit_mock.text_input.return_value = "password123"

sys.modules['streamlit'] = streamlit_mock

with patch('streamlit.session_state', streamlit_mock.session_state):
    import theogony.app as frontend_app


@pytest.fixture
def frontend_module():
    """
    Fixture, die das Frontend-Modul und Streamlit-Mock zurückgibt.
    """
    yield frontend_app, streamlit_mock


def test_authenticate_user_success():
    """Test eines erfolgreichen Logins."""
    # Erfolgreichen Login simulieren
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"access_token": "fake_token"}

    with patch('requests.post', return_value=mock_response):
        token = frontend_app.authenticate_user("testuser", "password123")

    assert token == "fake_token"


def test_authenticate_user_failure():
    """Test eines fehlgeschlagenen Logins."""
    # Fehlgeschlagenen Login simulieren
    mock_response = MagicMock()
    mock_response.status_code = 401

    with patch('requests.post', return_value=mock_response):
        token = frontend_app.authenticate_user("testuser", "wrong_password")

    assert token is None


def test_register_user_success():
    """Test einer erfolgreichen Registrierung."""
    # Erfolgreiche Registrierung simulieren
    mock_registration_response = MagicMock()
    mock_registration_response.status_code = 201

    mock_login_response = MagicMock()
    mock_login_response.status_code = 200
    mock_login_response.json.return_value = {"access_token": "new_user_token"}

    with patch('requests.post', side_effect=[mock_registration_response, mock_login_response]):
        token = frontend_app.register_user("newuser", "password123")

    assert token == "new_user_token"


def test_register_user_duplicate():
    """Test einer fehlgeschlagenen Registrierung wegen Duplikat-Benutzername."""
    # Duplikat-Benutzernamen simulieren
    mock_response = MagicMock()
    mock_response.status_code = 409

    with patch('requests.post', return_value=mock_response):
        token = frontend_app.register_user("existinguser", "password123")

    assert token is None


def test_register_user_server_error():
    """Test einer fehlgeschlagenen Registrierung wegen Serverfehlern."""
    # Serverfehler simulieren
    mock_response = MagicMock()
    mock_response.status_code = 500

    with patch('requests.post', return_value=mock_response):
        token = frontend_app.register_user("newuser", "password123")

    assert token is None
