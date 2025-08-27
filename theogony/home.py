import streamlit as st
from loguru import logger
import os
from uuid import UUID

from theogony import config as cfg
from theogony.config import SESSION_KEYS, LOGGING_CONFIG
from theogony.services import api
from theogony.components.login import show_login_page

logs_dir = os.path.dirname(LOGGING_CONFIG["theogony"]["log_file"])
if logs_dir and not os.path.exists(logs_dir):
    os.makedirs(logs_dir, exist_ok=True)

logger.add(
    LOGGING_CONFIG["theogony"]["log_file"],
    rotation=LOGGING_CONFIG["theogony"]["rotation"],
    level=LOGGING_CONFIG["theogony"]["level"],
    enqueue=True,
    backtrace=True,
    diagnose=False,
)
logger.info(f"API-Base-URL: {cfg.API_BASE_URL}")


KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]


st.set_page_config(
    page_title="🏛️ Theogony",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_data(ttl=300)
def cached_get_current_user(token: str):
    return api.get_current_user(token)

@st.cache_data(ttl=300)
def cached_get_user_gods(token: str):
    return api.get_user_gods(token)

@st.cache_data(ttl=30)
def cached_get_user_chats(token: str):
    return api.get_user_chats(token)

@st.cache_data(ttl=10)
def cached_get_chat_messages(token: str, chat_id: UUID):
    return api.get_chat_messages(token, chat_id)

def show_home_page() -> None:
    st.title("🏛️ Willkommen bei Theogony")
    st.write("Erstellen Sie Ihre eigenen mythologischen Götter und interagieren Sie mit ihnen!")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⚡ Götter erstellen")
        st.write("Erschaffen Sie einzigartige Gottheiten aus verschiedenen Mythologien.")
        if st.button("Neuen Gott erstellen", key="home_create_god", type="primary"):
            st.switch_page("pages/gods.py")

    with col2:
        st.subheader("💬 Chat")
        st.write("Sprechen Sie mit Ihren erschaffenen Göttern.")
        if st.button("Chat öffnen", key="home_open_chat", type="primary"):
            st.switch_page("pages/chat.py")

    token = st.session_state.get(KEY_USER_TOKEN)
    if token:
        gods = cached_get_user_gods(token) or []
        chats = cached_get_user_chats(token) or []

        st.markdown("---")
        st.subheader("📊 Ihre Aktivität")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Erstellte Götter", len(gods))
        with col2:
            st.metric("Aktive Chats", len(chats))
        with col3:
            total_messages = 0
            for chat in chats:
                messages = cached_get_chat_messages(token, chat['id']) or []
                total_messages += len(messages)
            st.metric("Gesendete Nachrichten", total_messages)

def main():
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
                st.switch_page("pages/how_to.py")
        return

    # Prüfe gültigen Benutzer aus Cache
    user_info = cached_get_current_user(token)
    if not user_info:
        if KEY_USER_TOKEN in st.session_state:
            del st.session_state[KEY_USER_TOKEN]
        st.rerun()
        return

    show_home_page()

if __name__ == "__main__":
    main()
