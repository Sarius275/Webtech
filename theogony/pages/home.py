"""
Startseite der Anwendung.

Warum/Wofür: Übersicht und schnelle Einstiege in zentrale Flows.
"""
import streamlit as st
from theogony.config import SESSION_KEYS

KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]


def show_home_page() -> None:
    """Rendern der Startseite."""
    st.title("🏛️ Willkommen bei Theogony")
    st.write("Erstellen Sie Ihre eigenen mythologischen Götter und interagieren Sie mit ihnen!")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⚡ Götter erstellen")
        st.write("Erschaffen Sie einzigartige Gottheiten aus verschiedenen Mythologien.")
        if st.button("Neuen Gott erstellen", key="home_create_god"):
            # Mehrstufiger Erstellungsfluss starten
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1

    with col2:
        st.subheader("💬 Chat")
        st.write("Sprechen Sie mit Ihren erschaffenen Göttern.")
        if st.button("Chat öffnen", key="home_open_chat"):
            st.info("Nutzen Sie die Navigation links, um zum Chat zu wechseln.")

