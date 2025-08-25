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

# Sicherstellen, dass das Log-Verzeichnis existiert
logs_dir = os.path.dirname(LOGGING_CONFIG["theogony"]["log_file"])
if logs_dir and not os.path.exists(logs_dir):
    os.makedirs(logs_dir, exist_ok=True)

# Zentrale Log-Konfiguration
logger.add(
    LOGGING_CONFIG["theogony"]["log_file"],
    rotation=LOGGING_CONFIG["theogony"]["rotation"],
    level=LOGGING_CONFIG["theogony"]["level"],
    enqueue=True,
    backtrace=True,
    diagnose=False,
)
logger.info(f"API-Base-URL: {cfg.API_BASE_URL}")

# Session Key
KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]


def run_app() -> None:
    """Haupteinstieg: Auth-Check, Sidebar und Seiten-Routing."""
    query_params = st.query_params
    if query_params.get("page") == "how-to":
        show_how_to_use()
        return

    token = st.session_state.get(KEY_USER_TOKEN)

    if not token:
        col1, col2 = st.columns([3, 1])
        with col1:
            show_login_page()
        with col2:
            st.write("### ❓ Hilfe benötigt?")
            if st.button("📖 How-to-Use anzeigen", type="secondary"):
                st.query_params["page"] = "how-to"
                st.rerun()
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
        # Reset query params when logging out
        if "page" in st.query_params:
            del st.query_params["page"]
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
