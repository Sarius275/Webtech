"""
Account-Verwaltung.

Warum/Wofür: Kapselt Account-Anzeige, Statistiken und Lösch-Flow.
"""
from typing import Any, Dict
import streamlit as st
from theogony.config import SESSION_KEYS
from theogony.services import api

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]


def show_account_page(user_info: Dict[str, Any]) -> None:
    """Rendern der Account-Seite."""
    st.title("👤 Account-Verwaltung")

    st.write(f"**Benutzername:** {user_info['username']}")
    st.write(f"**Account erstellt:** {user_info.get('created_at', 'Unbekannt')}")

    token = st.session_state.get(KEY_USER_TOKEN)
    gods = api.get_user_gods(token) or []
    chats = api.get_user_chats(token) or []

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Erstellte Götter", len(gods))
    with col2:
        st.metric("Aktive Chats", len(chats))
    with col3:
        total_messages = 0
        for chat in chats:
            messages = api.get_chat_messages(token, chat['id']) or []
            total_messages += len(messages)
        st.metric("Gesendete Nachrichten", total_messages)

    st.write("---")
    st.subheader("⚙️ Account-Aktionen")

    col1, col2 = st.columns(2)
    with col1:
        st.write("**Passwort ändern**")
        st.write("Derzeit nicht verfügbar. Kontaktieren Sie den Administrator.")
    with col2:
        st.write("**Account löschen**")
        if st.button("🗑️ Account dauerhaft löschen", type="secondary"):
            st.session_state["show_delete_confirmation"] = True

    if st.session_state.get("show_delete_confirmation", False):
        st.error("⚠️ **Warnung: Account-Löschung**")
        st.write("Diese Aktion kann **nicht rückgängig** gemacht werden!")
        st.write("Alle Ihre Götter, Chats und Nachrichten werden **dauerhaft gelöscht**.")

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("❌ Abbrechen"):
                st.session_state["show_delete_confirmation"] = False
                st.rerun()
        with col3:
            if st.button("🗑️ Endgültig löschen", type="primary"):
                if api.delete_user_account(token):
                    st.success("Account wurde gelöscht. Auf Wiedersehen!")
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.rerun()
                else:
                    st.error("Fehler beim Löschen des Accounts!")
