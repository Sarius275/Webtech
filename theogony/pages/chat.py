"""
Chat-Seite mit LLM-Integration via MCP-Server (Streamlit).

Warum/Wofür:
- Kapselt den kompletten Chat-Flow: Auswahl, Anzeige, Versand, LLM-Antwort.
- Nutzt Streamlit-Caching für performantere Backend-Aufrufe.
- Unterstützt Streaming von LLM-Antworten.
- Vollständiges Logging über Loguru (info-Level).
"""
import streamlit as st
from loguru import logger
from uuid import UUID

from theogony.config import SESSION_KEYS
from theogony.services import api

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]

# Konfiguriere die Seite
st.set_page_config(page_title="💬 Chat", page_icon="💬")


@st.cache_data(ttl=300)
def cached_get_user_gods(token: str):
    """Cache für Götter-Liste (5 Minuten)."""
    logger.info("Abruf der Benutzer-Götter im Cache.")
    return api.get_user_gods(token)


@st.cache_data(ttl=300)
def cached_get_current_user(token: str):
    """Cache für Benutzerinformationen (5 Minuten)."""
    logger.info("Abruf aktueller Benutzer im Cache.")
    return api.get_current_user(token)


@st.cache_data(ttl=30)
def cached_get_user_chats(token: str):
    """Cache für Chats des Benutzers (30 Sekunden)."""
    logger.info("Abruf Benutzer-Chats im Cache.")
    return api.get_user_chats(token)


@st.cache_data(ttl=10)
def cached_get_chat_messages(token: str, chat_id: UUID):
    """Cache für Nachrichten eines Chats (10 Sekunden)."""
    logger.info(f"Abruf Chat-Nachrichten für Chat {chat_id} im Cache.")
    return api.get_chat_messages(token, chat_id)


def check_authentication():
    """
    Prüft, ob der Benutzer angemeldet ist.

    Returns:
        bool: True, wenn Benutzer angemeldet, sonst False.
    """
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")
        logger.info("Nicht authentifizierter Zugriff auf Chat-Seite.")
        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return False
    return True


def show_chat_page() -> None:
    """
    Rendert die Chat-Seite inkl. Chat-Flow und LLM-Integration.
    Unterstützt Streaming von KI-Antworten.
    """
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        logger.info("Token nicht gefunden, Benutzer nicht authentifiziert.")
        st.stop()

    st.title("💬 Chat mit Göttern")
    gods = cached_get_user_gods(token)
    if not gods:
        st.info("Sie haben noch keine Götter erstellt. Erstellen Sie zuerst einen Gott.")
        logger.info("Benutzer ohne Götter versucht Chat zu öffnen.")
        if st.button("➕ Neuen Gott erstellen"):
            st.session_state[SESSION_KEYS["CREATION_MODE"]] = True
            st.session_state[SESSION_KEYS["CREATION_STEP"]] = 1
            st.rerun()
        return

    col1, col2 = st.columns([1, 3])

    # Linke Spalte: Gott & Chat Auswahl
    with col1:
        st.subheader("🏛️ Götter auswählen")
        selected_god_name = st.selectbox(
            "Mit welchem Gott möchten Sie sprechen?",
            options=[f"{god['name']} ({god['mythology']})" for god in gods],
            key="selected_god_for_chat",
        )

        if selected_god_name:
            selected_god = next(
                g for g in gods if f"{g['name']} ({g['mythology']})" == selected_god_name
            )
            logger.info(f"Gott ausgewählt: {selected_god['name']}")

            st.write("---")
            st.write(f"**{selected_god['name']}**")
            st.write(f"*{selected_god['mythology']}*")
            st.write(f"**Domäne:** {selected_god['domain']}")
            if selected_god.get("personality"):
                st.write(f"**Persönlichkeit:** {selected_god['personality']}")

            god_chats = cached_get_user_chats(token) or []
            god_specific_chats = [c for c in god_chats if c.get("god_id") == selected_god["id"]]

            st.write("---")
            st.subheader("📝 Bestehende Chats")

            if god_specific_chats:
                chat_options = [c["title"] for c in god_specific_chats]
                selected_chat_title = st.selectbox(
                    "Chat auswählen:", options=["Neuen Chat erstellen"] + chat_options, key="selected_chat"
                )
                if selected_chat_title != "Neuen Chat erstellen":
                    selected_chat = next(c for c in god_specific_chats if c["title"] == selected_chat_title)
                    st.session_state["current_chat_id"] = selected_chat["id"]
                    st.session_state["current_god_id"] = selected_god["id"]
            else:
                with st.form("create_first_chat"):
                    st.write("Erstellen Sie Ihren ersten Chat mit diesem Gott:")
                    new_chat_title = st.text_input(
                        "Chat-Titel:",
                        placeholder=f"Gespräch mit {selected_god['name']}",
                        value=f"Gespräch mit {selected_god['name']}",
                    )
                    if st.form_submit_button("💬 Chat erstellen"):
                        if new_chat_title:
                            new_chat = api.create_chat(token, selected_god["id"], new_chat_title)
                            if new_chat:
                                st.cache_data.clear()
                                st.session_state["current_chat_id"] = new_chat["id"]
                                st.session_state["current_god_id"] = selected_god["id"]
                                logger.info(f"Neuer Chat erstellt: {new_chat_title}")
                                st.success("Chat erstellt!")
                                st.rerun()
                            else:
                                logger.info("Fehler beim Erstellen des Chats.")
                                st.error("Fehler beim Erstellen des Chats!")

    # Rechte Spalte: Chat Verlauf & LLM
    with col2:
        st.subheader("💭 Chat-Unterhaltung")
        current_chat_id = st.session_state.get("current_chat_id")
        current_god_id = st.session_state.get("current_god_id")

        if current_chat_id and current_god_id:
            messages = cached_get_chat_messages(token, current_chat_id)
            current_god = next((g for g in gods if g["id"] == current_god_id), None)

            if current_god:
                st.write(f"**Chat mit {current_god['name']} ({current_god['mythology']})**")
                chat_container = st.container()
                with chat_container:
                    if messages:
                        for message in messages:
                            sender_type = message.get("sender_type", "user")
                            content = message.get("content", "")
                            timestamp = message.get("created_at", "")
                            if sender_type == "user":
                                with st.chat_message("user"):
                                    st.write(f"**Sie:** {content}")
                                    st.caption(f"🕐 {timestamp}")
                            else:
                                with st.chat_message("assistant"):
                                    st.write(f"**{current_god['name']}:** {content}")
                                    st.caption(f"🕐 {timestamp}")
                    else:
                        st.info(f"Beginnen Sie Ihr Gespräch mit {current_god['name']}!")

                st.write("---")
                with st.form("send_message", clear_on_submit=True):
                    user_message = st.text_area(
                        "Ihre Nachricht:",
                        placeholder=f"Schreiben Sie eine Nachricht an {current_god['name']}...",
                        key="user_message_input",
                    )
                    send_button = st.form_submit_button("📨 Senden", type="primary")

                    if send_button and user_message.strip():
                        logger.info(f"Benutzer sendet Nachricht an Chat {current_chat_id}")
                        sent_message = api.send_user_message(token, current_chat_id, user_message.strip())
                        if sent_message:
                            st.cache_data.clear()
                            chat_placeholder = st.empty()
                            full_reply = ""
                            try:
                                current_user = cached_get_current_user(token)
                                if current_user:
                                    with st.spinner(f"{current_god['name']} denkt nach..."):
                                        # Streaming der LLM-Antwort
                                        for chunk in api.generate_llm_response(token, UUID(current_chat_id), user_message.strip()):
                                            full_reply += chunk
                                            chat_placeholder.markdown(f"**{current_god['name']}:** {full_reply}")
                                    st.success(f"{current_god['name']} hat geantwortet!")
                                    logger.info(f"LLM-Antwort für Chat {current_chat_id} erfolgreich gestreamt.")
                                    st.rerun()
                                else:
                                    logger.info("Fehler beim Abrufen der Benutzerinformationen!")
                                    st.error("Fehler beim Abrufen der Benutzerinformationen!")
                            except Exception as llm_error:
                                logger.exception(f"LLM-Fehler: {llm_error}")
                                st.error(f"Fehler bei der KI-Antwort: {llm_error}")
                        else:
                            logger.info(f"Fehler beim Senden der Nachricht an Chat {current_chat_id}")
                            st.error("Fehler beim Senden der Nachricht!")
        else:
            st.info("Wählen Sie einen Gott und erstellen Sie einen Chat, um zu beginnen.")


if not check_authentication():
    st.stop()
else:
    show_chat_page()
