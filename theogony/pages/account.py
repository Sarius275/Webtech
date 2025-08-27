"""
Account-Verwaltung.

Warum/Wofür: Kapselt Account-Anzeige, Statistiken und Lösch-Flow.
"""
from typing import Any, Dict
import streamlit as st
from theogony.config import SESSION_KEYS
from theogony.services import api
from uuid import UUID

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]

# Konfiguriere die Seite
st.set_page_config(page_title="👤 Account", page_icon="👤")


@st.cache_data(ttl=300)
def cached_get_current_user(token: str):
    """Cache für Benutzerinfo (5 Minuten)."""
    return api.get_current_user(token)


@st.cache_data(ttl=300)
def cached_get_user_gods(token: str):
    """Cache für Götter-Liste (5 Minuten)."""
    return api.get_user_gods(token)


@st.cache_data(ttl=30)
def cached_get_user_chats(token: str):
    """Cache für Chats des Benutzers (30 Sekunden)."""
    return api.get_user_chats(token)


@st.cache_data(ttl=10)
def cached_get_chat_messages(token: str, chat_id: UUID):
    """Cache für Nachrichten eines Chats (10 Sekunden)."""
    return api.get_chat_messages(token, chat_id)


def check_authentication():
    """Prüft, ob der Benutzer angemeldet ist."""
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        st.write("Sie müssen sich anmelden, um Ihre Account-Informationen zu sehen.")
        st.info("💡 Gehen Sie zur Hauptseite, um sich anzumelden oder zu registrieren.")

        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return False, None

    # Lade Benutzerinformationen aus Cache
    user_info = cached_get_current_user(token)
    if not user_info:
        st.error("❌ Fehler beim Laden der Benutzerinformationen.")
        st.info("Bitte melden Sie sich erneut an.")
        if st.button("🏠 Zur Hauptseite", type="primary"):
            st.switch_page("home.py")
        return False, None

    return True, user_info


def show_account_page(user_info: Dict[str, Any] = None) -> None:
    """Rendern der Account-Seite."""
    token = st.session_state.get(KEY_USER_TOKEN)
    if not token:
        st.warning("🔐 **Anmeldung erforderlich**")
        return

    # Wenn user_info nicht übergeben wurde, lade es
    if not user_info:
        user_info = cached_get_current_user(token)
        if not user_info:
            st.error("❌ Fehler beim Laden der Benutzerinformationen.")
            return

    st.title("👤 Account-Verwaltung")

    st.write(f"**Benutzername:** {user_info['username']}")
    st.write(f"**Account erstellt:** {user_info.get('created_at', 'Unbekannt')}")

    # Götter & Chats aus Cache laden
    gods = cached_get_user_gods(token) or []
    chats = cached_get_user_chats(token) or []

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

    st.write("---")
    st.subheader("⚙️ Account-Aktionen")

    tab1, tab2, tab3 = st.tabs(["🔐 Passwort ändern", "✏️ Profil bearbeiten", "🗑️ Account löschen"])

    with tab1:
        st.write("### Passwort ändern")
        with st.form("change_password_form"):
            current_password = st.text_input("Aktuelles Passwort:", type="password")
            new_password = st.text_input("Neues Passwort:", type="password")
            confirm_password = st.text_input("Neues Passwort bestätigen:", type="password")

            if st.form_submit_button("🔐 Passwort ändern", type="primary"):
                if current_password and new_password and confirm_password:
                    if new_password == confirm_password:
                        if len(new_password) >= 8:
                            if api.change_password(token, current_password, new_password):
                                st.success("✅ Passwort erfolgreich geändert!")
                                st.cache_data.clear()  # Cache nach Änderung leeren
                            else:
                                st.error("❌ Fehler beim Ändern des Passworts. Prüfen Sie Ihr aktuelles Passwort.")
                        else:
                            st.error("Das neue Passwort muss mindestens 8 Zeichen lang sein.")
                    else:
                        st.error("Die neuen Passwörter stimmen nicht überein.")
                else:
                    st.error("Bitte füllen Sie alle Felder aus.")

    with tab2:
        st.write("### Benutzername ändern")
        with st.form("edit_profile_form"):
            new_username = st.text_input("Benutzername:", value=user_info['username'])

            if st.form_submit_button("💾 Benutzername speichern", type="primary"):
                if new_username.strip():
                    if len(new_username.strip()) >= 3:
                        username_changed = new_username.strip() != user_info['username']

                        if username_changed:
                            if api.change_username(token, new_username.strip()):
                                st.success("✅ Benutzername erfolgreich aktualisiert!")
                                st.info("Laden Sie die Seite neu, um die Änderungen zu sehen.")
                                st.cache_data.clear()  # Cache leeren
                            else:
                                st.error("❌ Fehler beim Aktualisieren des Benutzernamens. Benutzername möglicherweise bereits vergeben.")
                        else:
                            st.info("Keine Änderungen vorgenommen.")
                    else:
                        st.error("Benutzername muss mindestens 3 Zeichen lang sein.")
                else:
                    st.error("Benutzername darf nicht leer sein.")

    with tab3:
        st.write("### Account löschen")
        st.warning("⚠️ **Achtung:** Diese Aktion kann nicht rückgängig gemacht werden!")
        st.write("Alle Ihre Götter, Chats und Nachrichten werden dauerhaft gelöscht.")

        if st.button("🗑️ Account dauerhaft löschen", type="secondary"):
            st.session_state["show_delete_confirmation"] = True

    if st.session_state.get("show_delete_confirmation", False):
        st.error("⚠️ **Warnung: Account-Löschung**")
        st.write("Diese Aktion kann **nicht rückgängig** gemacht werden! Alle Ihre Daten werden **dauerhaft gelöscht**.")

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("❌ Abbrechen"):
                st.session_state["show_delete_confirmation"] = False
                st.rerun()
        with col3:
            if st.button("🗑️ Endgültig löschen", type="primary"):
                if api.delete_user_account(token):
                    st.success("Account wurde gelöscht. Auf Wiedersehen!")
                    st.cache_data.clear()  # Cache leeren
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.rerun()
                else:
                    st.error("Fehler beim Löschen des Accounts!")


authenticated, user_info = check_authentication()
if not authenticated:
    st.stop()
else:
    show_account_page(user_info)
