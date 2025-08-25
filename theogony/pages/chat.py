"""
Chat-Seite mit LLM-Integration via MCP-Server.

Warum/Wofür: Kapselt den kompletten Chat-Flow (Auswahl, Anzeige, Versand, LLM-Antwort).
"""
import streamlit as st
from loguru import logger
from uuid import UUID

from theogony.config import SESSION_KEYS
from theogony.services import api

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_SELECTED_GOD = SESSION_KEYS["SELECTED_GOD"]

# Konfiguriere die Seite
st.set_page_config(page_title="💬 Chat", page_icon="💬")


def check_authentication():
    """Prüft ob der Benutzer angemeldet ist."""
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.write("Sie müssen sich anmelden, um mit Ihren Göttern zu chatten.")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")

        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return False
    return True


def show_chat_page() -> None:
    """Rendern der Chat-Seite."""
    # Prüfe Login-Status
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.write("Sie müssen sich anmelden, um mit Ihren Göttern zu chatten.")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")

        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return

    st.title("💬 Chat mit Göttern")

    gods = api.get_user_gods(token)
    if not gods:
        st.info("Sie haben noch keine Götter erstellt. Erstellen Sie zuerst einen Gott, um mit ihm zu chatten.")
        if st.button("➕ Neuen Gott erstellen"):
            st.session_state[SESSION_KEYS["CREATION_MODE"]] = True
            st.session_state[SESSION_KEYS["CREATION_STEP"]] = 1
            st.rerun()
        return

    col1, col2 = st.columns([1, 3])

    with col1:
        st.subheader("🏛️ Götter auswählen")
        selected_god_name = st.selectbox(
            "Mit welchem Gott möchten Sie sprechen?",
            options=[f"{god['name']} ({god['mythology']})" for god in gods],
            key="selected_god_for_chat",
        )

        if selected_god_name:
            selected_god = next(g for g in gods if f"{g['name']} ({g['mythology']})" == selected_god_name)

            st.write("---")
            st.write(f"**{selected_god['name']}**")
            st.write(f"*{selected_god['mythology']}*")
            st.write(f"**Domäne:** {selected_god['domain']}")
            if selected_god.get("personality"):
                st.write(f"**Persönlichkeit:** {selected_god['personality']}")

            god_chats = api.get_user_chats(token) or []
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

                    # Chat-Verwaltungsoptionen
                    st.write("**Chat-Verwaltung:**")
                    col_rename, col_delete = st.columns(2)

                    with col_rename:
                        if st.button("✏️ Umbenennen", key=f"rename_chat_{selected_chat['id']}"):
                            st.session_state[f"renaming_chat_{selected_chat['id']}"] = True
                            st.rerun()

                    with col_delete:
                        if st.button("🗑️ Löschen", key=f"delete_chat_{selected_chat['id']}"):
                            if st.session_state.get(f"confirm_delete_chat_{selected_chat['id']}", False):
                                if api.delete_chat(token, UUID(selected_chat['id'])):
                                    st.success("Chat gelöscht!")
                                    # Chat-Auswahl zurücksetzen
                                    if "current_chat_id" in st.session_state:
                                        del st.session_state["current_chat_id"]
                                    if f"confirm_delete_chat_{selected_chat['id']}" in st.session_state:
                                        del st.session_state[f"confirm_delete_chat_{selected_chat['id']}"]
                                    st.rerun()
                                else:
                                    st.error("Fehler beim Löschen des Chats!")
                            else:
                                st.session_state[f"confirm_delete_chat_{selected_chat['id']}"] = True
                                st.warning("⚠️ Chat wirklich löschen? Klicken Sie erneut zum Bestätigen.")
                                st.rerun()

                    # Umbenennen-Dialog
                    if st.session_state.get(f"renaming_chat_{selected_chat['id']}", False):
                        with st.form(f"rename_chat_form_{selected_chat['id']}"):
                            st.write("**Chat umbenennen:**")
                            new_title = st.text_input(
                                "Neuer Titel:",
                                value=selected_chat['title'],
                                key=f"new_title_{selected_chat['id']}"
                            )

                            col_save, col_cancel = st.columns(2)
                            with col_cancel:
                                if st.form_submit_button("❌ Abbrechen"):
                                    st.session_state[f"renaming_chat_{selected_chat['id']}"] = False
                                    st.rerun()

                            with col_save:
                                if st.form_submit_button("💾 Speichern"):
                                    if new_title.strip():
                                        if api.update_chat_title(token, UUID(selected_chat['id']), new_title.strip()):
                                            st.success("Chat umbenannt!")
                                            st.session_state[f"renaming_chat_{selected_chat['id']}"] = False
                                            st.rerun()
                                        else:
                                            st.error("Fehler beim Umbenennen!")
                                    else:
                                        st.error("Titel darf nicht leer sein!")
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
                                st.session_state["current_chat_id"] = new_chat["id"]
                                st.session_state["current_god_id"] = selected_god["id"]
                                st.success("Chat erstellt!")
                                st.rerun()
                            else:
                                st.error("Fehler beim Erstellen des Chats!")

    with col2:
        st.subheader("💭 Chat-Unterhaltung")

        current_chat_id = st.session_state.get("current_chat_id")
        current_god_id = st.session_state.get("current_god_id")

        if current_chat_id and current_god_id:
            messages = api.get_chat_messages(token, current_chat_id)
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
                    col_send1, col_send2, col_send3 = st.columns([1, 1, 1])
                    with col_send2:
                        send_button = st.form_submit_button("📨 Senden", type="primary")

                    if send_button and user_message.strip():
                        sent_message = api.send_user_message(token, current_chat_id, user_message.strip())
                        if sent_message:
                            with st.spinner(f"{current_god['name']} denkt nach..."):
                                try:
                                    # Benutzer-ID aus dem aktuellen Token holen
                                    current_user = api.get_current_user(token)
                                    if current_user:
                                        user_id = UUID(current_user.get("id"))

                                        # LLM-Antwort über den Backend-Endpunkt generieren
                                        llm_result = api.generate_llm_response(
                                            token,
                                            user_id,
                                            UUID(current_chat_id),
                                            user_message.strip()
                                        )

                                        if llm_result.get("success"):
                                            st.success(f"{current_god['name']} hat geantwortet!")
                                            st.rerun()
                                        else:
                                            st.error(
                                                f"Fehler bei der Antwort-Generierung: {llm_result.get('error', 'Unbekannter Fehler')}"
                                            )
                                    else:
                                        st.error("Fehler beim Abrufen der Benutzerinformationen!")

                                except Exception as llm_error:
                                    logger.exception(f"LLM-Fehler: {llm_error}")
                                    st.error(f"Fehler bei der KI-Antwort: {llm_error}")
                        else:
                            st.error("Fehler beim Senden der Nachricht!")
        else:
            st.info("Wählen Sie einen Gott und erstellen Sie einen Chat, um zu beginnen.")


# Hauptfunktion für diese Seite
if not check_authentication():
    st.stop()
else:
    show_chat_page()
