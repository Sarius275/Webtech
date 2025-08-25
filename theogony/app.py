import os
import streamlit as st
from loguru import logger

from theogony import config as cfg
from theogony.config import SESSION_KEYS, LOGGING_CONFIG
from theogony.services import api
from theogony.pages._login import show_login_page
from theogony.pages._home import show_home_page
from theogony.pages._gods import show_gods_page
from theogony.pages._chat import show_chat_page
from theogony.pages._how_to import show_how_to_use
from theogony.pages._account import show_account_page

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
    # Initialisiere Navigation im Session State
    if "current_page" not in st.session_state:
        st.session_state.current_page = "Startseite"

    query_params = st.query_params
    if query_params.get("page") == "how-to":
        show_how_to_use()
        return

    token = st.session_state.get(KEY_USER_TOKEN)

    if not token:
        col1, col2 = st.columns([2, 1])
        with col1:
            show_login_page()
        with col2:
            st.markdown("---")
            st.markdown("### 💡 Benötigen Sie Hilfe?")
            st.write("Lernen Sie, wie Theogony funktioniert:")
            if st.button("📚 Anleitung öffnen", type="secondary", use_container_width=True):
                st.query_params["page"] = "how-to"
                st.rerun()
        return

    user_info = api.get_current_user(token)
    if not user_info:
        if KEY_USER_TOKEN in st.session_state:
            del st.session_state[KEY_USER_TOKEN]
        st.rerun()
        return

    # Sidebar und Navigation
    st.sidebar.title("🏛️ Theogony")
    st.sidebar.write(f"Willkommen, **{user_info['username']}**!")
    st.sidebar.markdown("---")

    # Navigation Buttons
    st.sidebar.markdown("### 📍 Navigation")

    if st.sidebar.button("🏠 Startseite", use_container_width=True,
                         type="primary" if st.session_state.current_page == "Startseite" else "secondary"):
        st.session_state.current_page = "Startseite"
        st.rerun()

    if st.sidebar.button("⚡ Meine Götter", use_container_width=True,
                         type="primary" if st.session_state.current_page == "Götter" else "secondary"):
        st.session_state.current_page = "Götter"
        st.rerun()

    if st.sidebar.button("💬 Chat", use_container_width=True,
                         type="primary" if st.session_state.current_page == "Chat" else "secondary"):
        st.session_state.current_page = "Chat"
        st.rerun()

    if st.sidebar.button("📚 Anleitung", use_container_width=True,
                         type="primary" if st.session_state.current_page == "Anleitung" else "secondary"):
        st.session_state.current_page = "Anleitung"
        st.rerun()

    if st.sidebar.button("👤 Mein Account", use_container_width=True,
                         type="primary" if st.session_state.current_page == "Account" else "secondary"):
        st.session_state.current_page = "Account"
        st.rerun()

    st.sidebar.markdown("---")
    if st.sidebar.button("🚪 Abmelden", type="secondary", use_container_width=True):
        for key in list(st.session_state.keys()):
            if key.startswith(("current_", "creation_", "editing_", "confirm_", "renaming_", "show_")):
                del st.session_state[key]
        if KEY_USER_TOKEN in st.session_state:
            del st.session_state[KEY_USER_TOKEN]
        if "page" in st.query_params:
            del st.query_params["page"]
        st.rerun()

    # Routing basierend auf Session State
    if st.session_state.current_page == "Startseite":
        show_home_page()
    elif st.session_state.current_page == "Götter":
        show_gods_page()
    elif st.session_state.current_page == "Chat":
        show_chat_page()
    elif st.session_state.current_page == "Anleitung":
        show_how_to_use()
    elif st.session_state.current_page == "Account":
        show_account_page(user_info)


if __name__ == "__main__":
    # Konfiguriere Streamlit
    st.set_page_config(
        page_title="🏛️ Theogony",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    run_app()
