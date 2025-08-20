import os
import streamlit as st
from loguru import logger

from theogony import config as cfg
from theogony.config import SESSION_KEYS, LOGGING_CONFIG
from theogony.services import api
from theogony.pages.login import show_login_page
from theogony.pages.home import show_home_page
from theogony.pages.gods import show_gods_page
from theogony.pages.chat import show_chat_page
from theogony.pages.how_to import show_how_to_use
from theogony.pages.account import show_account_page

# Kubernetes-Overrides berücksichtigen
_k8s = cfg.get_kubernetes_config()
if "api_base_url" in _k8s:
    cfg.API_BASE_URL = _k8s["api_base_url"]
    logger.info(f"Verwende Kubernetes API-URL: {cfg.API_BASE_URL}")

# Logs-Verzeichnis sicherstellen
logs_dir = os.path.dirname(LOGGING_CONFIG["theogony"]["log_file"])
if logs_dir and not os.path.exists(logs_dir):
    os.makedirs(logs_dir, exist_ok=True)

# Einheitliche Logger-Konfiguration
logger.add(
    LOGGING_CONFIG["theogony"]["log_file"],
    rotation=LOGGING_CONFIG["theogony"]["rotation"],
    level=LOGGING_CONFIG["theogony"]["level"],
    enqueue=True,
    backtrace=True,
    diagnose=False,
)
logger.info(f"API-Base-URL: {cfg.API_BASE_URL}")

# Session Keys
KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]


def run_app() -> None:
    """Haupteinstieg: Auth-Check, Sidebar und Seiten-Routing."""
    token = st.session_state.get(KEY_USER_TOKEN)

    if not token:
        show_login_page()
        return

    user_info = api.get_current_user(token)
    if not user_info:
        # Sitzung abgelaufen oder ungültig; Token entfernen und neu rendern
        if KEY_USER_TOKEN in st.session_state:
            del st.session_state[KEY_USER_TOKEN]
        st.rerun()
        return

    # Sidebar und Navigation
    st.sidebar.title("🏛️ Theogony")
    st.sidebar.write(f"Willkommen, **{user_info['username']}**!")

    page = st.sidebar.selectbox(
        "Navigation",
        ["🏠 Startseite", "⚡ Meine Götter", "💬 Chat", "❓ How-to-Use", "👤 Account"],
    )

    if st.sidebar.button("Abmelden"):
        if KEY_USER_TOKEN in st.session_state:
            del st.session_state[KEY_USER_TOKEN]
        st.rerun()

    if page == "🏠 Startseite":
        show_home_page()
    elif page == "⚡ Meine Götter":
        show_gods_page()
    elif page == "💬 Chat":
        show_chat_page()
    elif page == "❓ How-to-Use":
        show_how_to_use()
    elif page == "👤 Account":
        show_account_page(user_info)


if __name__ == "__main__":
    run_app()
