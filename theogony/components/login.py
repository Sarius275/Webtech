"""
Login- und Registrierungskomponente.

Warum/Wofür: Trennt Auth-UI vom restlichen Anwendungs-Layout.
"""
import streamlit as st
from loguru import logger
from theogony.config import SESSION_KEYS
from theogony.services.api import login_user, register_user

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]


def show_login_page() -> None:
    """Rendern der Login-/Registrierungsansicht."""
    # Prüfe ob bereits eingeloggt
    token = st.session_state.get(KEY_USER_TOKEN)
    if token:
        st.success("✅ Sie sind bereits angemeldet!")
        st.info("🏠 Nutzen Sie die Navigation, um die Anwendung zu verwenden.")
        return

    st.title("🏛️ Theogony - Willkommen")
    st.write("Erstellen Sie mythologische Götter und chatten Sie mit ihnen!")

    tab1, tab2 = st.tabs(["Anmelden", "Registrieren"])

    with tab1:
        st.subheader("Anmelden")
        with st.form("login_form"):
            username = st.text_input("Benutzername")
            password = st.text_input("Passwort", type="password")
            submit_button = st.form_submit_button("Anmelden", type="primary")

            if submit_button:
                if username and password:
                    token = login_user(username, password)
                    if token:
                        st.session_state[KEY_USER_TOKEN] = token
                        st.success("Erfolgreich angemeldet!")
                        logger.info(f"Benutzer '{username}' erfolgreich angemeldet mit Token {token}")
                        st.rerun()
                    else:
                        st.error("Ungültiger Benutzername oder Passwort")
                        logger.info(f"Anmeldeversuch fehlgeschlagen für Benutzername '{username}'")
                else:
                    st.error("Bitte geben Sie Benutzername und Passwort ein")

    with tab2:
        st.subheader("Registrieren")
        with st.form("register_form"):
            reg_username = st.text_input("Neuer Benutzername")
            reg_password = st.text_input("Neues Passwort", type="password")
            reg_password_confirm = st.text_input("Passwort bestätigen", type="password")
            register_button = st.form_submit_button("Registrieren", type="primary")

            if register_button:
                if reg_username and reg_password and reg_password_confirm:
                    if reg_password == reg_password_confirm:
                        if len(reg_username) >= 3 and len(reg_password) >= 8:
                            if register_user(reg_username, reg_password):
                                st.success("Registrierung erfolgreich! Sie können sich jetzt anmelden.")
                                st.balloons()
                            else:
                                st.error("Registrierung fehlgeschlagen. Benutzername möglicherweise bereits vergeben.")
                                logger.info(f"Registrierungsversuch fehlgeschlagen für Benutzername '{reg_username}'")
                        else:
                            st.error("Benutzername muss mindestens 3 und Passwort mindestens 8 Zeichen lang sein.")
                            logger.info("Registrierungsversuch mit ungültigen Eingaben")
                    else:
                        st.error("Passwörter stimmen nicht überein")
                else:
                    st.error("Bitte füllen Sie alle Felder aus")
