import streamlit as st
import requests
import os
import asyncio
from typing import Dict, Optional, Any, List
from loguru import logger

from config import (
    API_BASE_URL,
    SESSION_KEYS,
    LOGGING_CONFIG,
    MYTHOLOGIES,
    get_kubernetes_config
)
from mcp_client import llm_client

k8s_config = get_kubernetes_config()
if "api_base_url" in k8s_config:
    API_BASE_URL = k8s_config["api_base_url"]
    logger.info(f"Verwende Kubernetes API-URL: {API_BASE_URL}")

logs_dir = os.path.dirname(LOGGING_CONFIG["theogony"]["log_file"])
if not os.path.exists(logs_dir) and logs_dir != '':
    os.makedirs(logs_dir)

# Einheitliche Logger-Konfiguration
# Warum: Rotierende Logs mit Queue und Backtrace für bessere Diagnose im Betrieb
logger.add(
    LOGGING_CONFIG["theogony"]["log_file"],
    rotation=LOGGING_CONFIG["theogony"]["rotation"],
    level=LOGGING_CONFIG["theogony"]["level"],
    enqueue=True,
    backtrace=True,
    diagnose=False
)
logger.info(f"API-Basis-URL auf {API_BASE_URL} konfiguriert")

KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_SHOW_HOW_TO = SESSION_KEYS["SHOW_HOW_TO"]
KEY_SELECTED_GOD = SESSION_KEYS["SELECTED_GOD"]
KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]

def authenticate_user(username: str, password: str) -> Optional[str]:
    """
    Authentifiziert einen Benutzer mit Benutzername und Passwort.

    Warum: Trennt HTTP-Transport vom UI-Code und kapselt Fehlerbehandlung.

    Args:
        username: Der Benutzername des Benutzers
        password: Das Passwort des Benutzers

    Returns:
        Optional[str]: Das JWT-Token bei erfolgreicher Authentifizierung, sonst None
    """
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        if response.status_code == 200:
            token_data = response.json()
            logger.info(f"Benutzer {username} erfolgreich authentifiziert")
            return token_data["access_token"]
        else:
            logger.warning(f"Authentifizierung für {username} fehlgeschlagen: {response.status_code}")
            return None
    except Exception as authentication_exception:
        logger.exception(f"Fehler bei der Authentifizierung: {authentication_exception}")
        return None

def register_user(username: str, password: str) -> bool:
    """
    Registriert einen neuen Benutzer.

    Warum: Kapselt API-Aufruf und vereinheitlicht Logging/Fehler.

    Args:
        username: Der gewünschte Benutzername
        password: Das gewünschte Passwort

    Returns:
        bool: True bei erfolgreicher Registrierung, sonst False
    """
    try:
        response = requests.post(
            f"{API_BASE_URL}/auth/register",
            json={"username": username, "password": password}
        )
        if response.status_code == 201:
            logger.info(f"Benutzer {username} erfolgreich registriert")
            return True
        else:
            logger.warning(f"Registrierung für {username} fehlgeschlagen: {response.status_code}")
            return False
    except Exception as registration_exception:
        logger.exception(f"Fehler bei der Registrierung: {registration_exception}")
        return False

def get_current_user(token: str) -> Optional[Dict[str, Any]]:
    """
    Holt die Informationen des aktuell angemeldeten Benutzers.

    Warum: Liefert konsistente User-Infos für Navigation/State.

    Args:
        token: Das JWT-Token des Benutzers

    Returns:
        Optional[Dict[str, Any]]: Die Benutzerinformationen oder None bei Fehler
    """
    try:
        response = requests.get(
            f"{API_BASE_URL}/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f"Fehler beim Abrufen der Benutzerinformationen: {response.status_code}")
            return None
    except Exception as current_user_exception:
        logger.exception(f"Fehler beim Abrufen der Benutzerinformationen: {current_user_exception}")
        return None

def delete_user_account(token: str) -> bool:
    """
    Löscht das Benutzerkonto des aktuell angemeldeten Benutzers.

    Warum: Bietet UI eine klare, gekapselte Delete-Operation.

    Args:
        token: Das JWT-Token des Benutzers

    Returns:
        bool: True bei erfolgreicher Löschung, sonst False
    """
    try:
        response = requests.delete(
            f"{API_BASE_URL}/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 204:
            logger.info("Benutzerkonto erfolgreich gelöscht")
            return True
        else:
            logger.warning(f"Fehler beim Löschen des Benutzerkontos: {response.status_code}")
            return False
    except Exception as delete_account_exception:
        logger.exception(f"Fehler beim Löschen des Benutzerkontos: {delete_account_exception}")
        return False

def get_user_gods(token: str) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Götter des angemeldeten Benutzers.

    Warum: Grundlage für Übersichts- und Auswahlansichten.

    Args:
        token: Das JWT-Token des Benutzers

    Returns:
        Optional[List[Dict[str, Any]]]: Liste der Götter oder None bei Fehler
    """
    try:
        response = requests.get(
            f"{API_BASE_URL}/gods",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f"Fehler beim Abrufen der Götter: {response.status_code}")
            return None
    except Exception as user_gods_exception:
        logger.exception(f"Fehler beim Abrufen der Götter: {user_gods_exception}")
        return None

def create_god(token: str, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Erstellt einen neuen Gott.

    Warum: Kapselt Create-Flow inkl. Logging/Fehler.

    Args:
        token: Das JWT-Token des Benutzers
        god_data: Die Daten für den neuen Gott

    Returns:
        Optional[Dict[str, Any]]: Der erstellte Gott oder None bei Fehler
    """
    try:
        response = requests.post(
            f"{API_BASE_URL}/gods",
            json=god_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 201:
            logger.info(f"Gott erfolgreich erstellt: {god_data.get('name', 'Unbekannt')}")
            return response.json()
        else:
            logger.warning(f"Fehler beim Erstellen des Gottes: {response.status_code} - {response.text}")
            return None
    except Exception as create_god_exception:
        logger.exception(f"Fehler beim Erstellen des Gottes: {create_god_exception}")
        return None

def update_god(token: str, god_id: str, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Aktualisiert einen bestehenden Gott.

    Warum: Liefert UI einen einfachen Update-Hook.

    Args:
        token: Das JWT-Token des Benutzers
        god_id: Die ID des zu aktualisierenden Gottes
        god_data: Die neuen Daten für den Gott

    Returns:
        Optional[Dict[str, Any]]: Der aktualisierte Gott oder None bei Fehler
    """
    try:
        response = requests.put(
            f"{API_BASE_URL}/gods/{god_id}",
            json=god_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            logger.info(f"Gott erfolgreich aktualisiert: {god_id}")
            return response.json()
        else:
            logger.warning(f"Fehler beim Aktualisieren des Gottes: {response.status_code}")
            return None
    except Exception as update_god_exception:
        logger.exception(f"Fehler beim Aktualisieren des Gottes: {update_god_exception}")
        return None

def delete_god(token: str, god_id: str) -> bool:
    """
    Löscht einen Gott.

    Warum: Kapselt Delete-Flow inkl. Logging.

    Args:
        token: Das JWT-Token des Benutzers
        god_id: Die ID des zu löschenden Gottes

    Returns:
        bool: True bei erfolgreicher Löschung, sonst False
    """
    try:
        response = requests.delete(
            f"{API_BASE_URL}/gods/{god_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 204:
            logger.info(f"Gott erfolgreich gelöscht: {god_id}")
            return True
        else:
            logger.warning(f"Fehler beim Löschen des Gottes: {response.status_code}")
            return False
    except Exception as delete_god_exception:
        logger.exception(f"Fehler beim Löschen des Gottes: {delete_god_exception}")
        return False

def get_user_chats(token: str) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Chats des angemeldeten Benutzers.

    Warum: Grundlage für Chat-Auswahl und Übersicht.

    Args:
        token: Das JWT-Token des Benutzers

    Returns:
        Optional[List[Dict[str, Any]]]: Liste der Chats oder None bei Fehler
    """
    try:
        response = requests.get(
            f"{API_BASE_URL}/chats",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f"Fehler beim Abrufen der Chats: {response.status_code}")
            return None
    except Exception as chats_retrieval_exception:
        logger.exception(f"Fehler beim Abrufen der Chats: {chats_retrieval_exception}")
        return None

def create_chat(token: str, god_id: str, title: str) -> Optional[Dict[str, Any]]:
    """
    Erstellt einen neuen Chat mit einem Gott.

    Warum: Kapselt API-Aufruf und Validierung im UI-Fluss.

    Args:
        token: Das JWT-Token des Benutzers
        god_id: Die ID des Gottes, mit dem der Chat erstellt werden soll
        title: Der Titel des Chats

    Returns:
        Optional[Dict[str, Any]]: Der erstellte Chat oder None bei Fehler
    """
    try:
        chat_data = {
            "god_id": god_id,
            "title": title
        }
        response = requests.post(
            f"{API_BASE_URL}/chats",
            json=chat_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 201:
            logger.info(f"Chat erfolgreich erstellt: {title}")
            return response.json()
        else:
            logger.warning(f"Fehler beim Erstellen des Chats: {response.status_code}")
            return None
    except Exception as chat_creation_exception:
        logger.exception(f"Fehler beim Erstellen des Chats: {chat_creation_exception}")
        return None

def get_chat_messages(token: str, chat_id: str) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Nachrichten eines Chats.

    Warum: Dient als Datenquelle für die Chat-Anzeige.

    Args:
        token: Das JWT-Token des Benutzers
        chat_id: Die ID des Chats, dessen Nachrichten abgerufen werden sollen

    Returns:
        Optional[List[Dict[str, Any]]]: Liste der Nachrichten oder None bei Fehler
    """
    try:
        response = requests.get(
            f"{API_BASE_URL}/chats/{chat_id}/messages",
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 200:
            return response.json()
        else:
            logger.warning(f"Fehler beim Abrufen der Chat-Nachrichten: {response.status_code}")
            return None
    except Exception as chat_messages_exception:
        logger.exception(f"Fehler beim Abrufen der Chat-Nachrichten: {chat_messages_exception}")
        return None

def send_user_message(token: str, chat_id: str, message: str) -> Optional[Dict[str, Any]]:
    """
    Sendet eine Benutzer-Nachricht in einen Chat.

    Warum: Kapselt Sendelogik und Fehlerszenarien für das UI.

    Args:
        token: Das JWT-Token des Benutzers
        chat_id: Die ID des Chats, in den die Nachricht gesendet werden soll
        message: Der Inhalt der Nachricht

    Returns:
        Optional[Dict[str, Any]]: Die gesendete Nachricht oder None bei Fehler
    """
    try:
        message_data = {
            "message": message
        }
        response = requests.post(
            f"{API_BASE_URL}/chats/{chat_id}/messages",
            json=message_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        if response.status_code == 201:
            logger.info(f"Nachricht erfolgreich gesendet in Chat {chat_id}")
            return response.json()
        else:
            logger.warning(f"Fehler beim Senden der Nachricht: {response.status_code}")
            return None
    except Exception as send_message_exception:
        logger.exception(f"Fehler beim Senden der Nachricht: {send_message_exception}")
        return None

def show_login_page():
    """
    Zeigt die Login-Seite an.

    Warum: Einstiegspunkt für Auth-Flow und Registrierung im UI.
    """
    st.title("🏛️ Theogony - Login")

    tab1, tab2 = st.tabs(["Anmelden", "Registrieren"])

    with tab1:
        st.subheader("Anmelden")
        with st.form("login_form"):
            username = st.text_input("Benutzername")
            password = st.text_input("Passwort", type="password")
            submit_button = st.form_submit_button("Anmelden")

            if submit_button:
                if username and password:
                    token = authenticate_user(username, password)
                    if token:
                        st.session_state[KEY_USER_TOKEN] = token
                        st.success("Erfolgreich angemeldet!")
                        st.rerun()
                    else:
                        st.error("Ungültiger Benutzername oder Passwort")
                else:
                    st.error("Bitte geben Sie Benutzername und Passwort ein")

    with tab2:
        st.subheader("Registrieren")
        with st.form("register_form"):
            reg_username = st.text_input("Neuer Benutzername")
            reg_password = st.text_input("Neues Passwort", type="password")
            reg_password_confirm = st.text_input("Passwort bestätigen", type="password")
            register_button = st.form_submit_button("Registrieren")

            if register_button:
                if reg_username and reg_password and reg_password_confirm:
                    if reg_password == reg_password_confirm:
                        if len(reg_username) >= 3 and len(reg_password) >= 8:
                            if register_user(reg_username, reg_password):
                                st.success("Registrierung erfolgreich! Sie können sich jetzt anmelden.")
                            else:
                                st.error("Registrierung fehlgeschlagen. Benutzername möglicherweise bereits vergeben.")
                        else:
                            st.error("Benutzername muss mindestens 3 und Passwort mindestens 8 Zeichen lang sein.")
                    else:
                        st.error("Passwörter stimmen nicht überein")
                else:
                    st.error("Bitte füllen Sie alle Felder aus")

def show_main_app():
    """
    Zeigt die Hauptanwendung für angemeldete Benutzer an.

    Warum: Orchestriert Navigation und Seiten-Rendering basierend auf Auth-Zustand.
    """
    token = st.session_state.get(KEY_USER_TOKEN)
    user_info = get_current_user(token)

    if not user_info:
        st.error("Sitzung abgelaufen. Bitte melden Sie sich erneut an.")
        # Warum: Token entfernen und sofort neu rendern, um UI in den Login-Zustand zu bringen
        if KEY_USER_TOKEN in st.session_state:
            del st.session_state[KEY_USER_TOKEN]
        st.rerun()

    st.sidebar.title("🏛️ Theogony")
    st.sidebar.write(f"Willkommen, **{user_info['username']}**!")

    page = st.sidebar.selectbox(
        "Navigation",
        ["🏠 Startseite", "⚡ Meine Götter", "💬 Chat", "❓ How-to-Use", "👤 Account"]
    )

    if st.sidebar.button("Abmelden"):
        # Warum: Abmelden löscht nur das Token; ein rerun aktualisiert die Seite sofort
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


def show_home_page():
    """
    Zeigt die Startseite der Anwendung an.
    """
    st.title("🏛️ Willkommen bei Theogony")
    st.write("Erstellen Sie Ihre eigenen mythologischen Götter und interagieren Sie mit ihnen!")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("⚡ Götter erstellen")
        st.write("Erschaffen Sie einzigartige Gottheiten aus verschiedenen Mythologien.")
        if st.button("Neuen Gott erstellen", key="home_create_god"):
            # Warum: Creation-Flow ist mehrstufig; Flags im Session-State steuern die Ansicht
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1

    with col2:
        st.subheader("💬 Chat")
        st.write("Sprechen Sie mit Ihren erschaffenen Göttern.")
        if st.button("Chat öffnen", key="home_open_chat"):
            # Warum: Navigation wird über die Sidebar gesteuert; Hinweis für Nutzer statt no-op
            st.info("Nutzen Sie die Navigation links, um zum Chat zu wechseln.")


def show_gods_page():
    """
    Zeigt die Götter-Übersichtsseite an.
    """
    st.title("⚡ Meine Götter")

    if st.session_state.get(KEY_CREATION_MODE, False):
        show_god_creation()
    else:
        token = st.session_state.get(KEY_USER_TOKEN)
        gods = get_user_gods(token)

        if gods:
            st.write(f"Sie haben **{len(gods)}** Götter erstellt:")

            for god in gods:
                with st.expander(f"{god['name']} ({god['mythology']})", expanded=False):
                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.write(f"**Zuständigkeitsbereich:** {god['domain']}")
                        if god.get('description'):
                            st.write(f"**Beschreibung:** {god['description']}")
                        if god.get('personality'):
                            st.write(f"**Persönlichkeit:** {god['personality']}")
                        if god.get('powers'):
                            st.write(f"**Kräfte:** {god['powers']}")

                    with col2:
                        if st.button("🗑️ Löschen", key=f"delete_{god['id']}"):
                            if delete_god(token, god['id']):
                                st.success("Gott gelöscht!")
                                st.rerun()
                            else:
                                st.error("Fehler beim Löschen!")

                        if st.button("💬 Chat", key=f"chat_{god['id']}"):
                            # Warum: Vorauswahl für Chat-Seite im State ablegen (Seitenwechsel via Sidebar)
                            st.session_state[KEY_SELECTED_GOD] = god['id']
                            st.info("Öffnen Sie links den Chat, um fortzufahren.")
        else:
            st.info("Sie haben noch keine Götter erstellt.")
            st.write("Erschaffen Sie Ihren ersten mythologischen Gott!")

        if st.button("➕ Neuen Gott erstellen", type="primary"):
            # Warum: Startet den mehrstufigen Erstellungsfluss
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1
            st.rerun()


def show_god_creation():
    """
    Zeigt die Gott-Erstellungsseite an.
    """
    st.subheader("🏛️ Neuen Gott erstellen")

    step = st.session_state.get(KEY_CREATION_STEP, 1)

    if step == 1:
        show_god_creation_step1()
    elif step == 2:
        show_god_creation_step2()
    elif step == 3:
        show_god_creation_step3()


def show_god_creation_step1():
    """
    Schritt 1: Mythologie auswählen
    """
    st.write("### Schritt 1: Mythologie wählen")
    st.write("Wählen Sie die mythologische Tradition, aus der Ihr Gott stammen soll:")

    mythology = st.selectbox(
        "Mythologie:",
        list(MYTHOLOGIES.keys()),
        format_func=lambda x: f"{MYTHOLOGIES[x]['flag']} {MYTHOLOGIES[x]['name']}",
        key="mythology_select"
    )

    if mythology:
        myth_info = MYTHOLOGIES[mythology]
        st.info(f"**{myth_info['name']}:** {myth_info['description']}")

        st.write("**Typische Gottheiten dieser Mythologie:**")
        examples = {
            "griechisch": ["Zeus (Himmel)", "Athena (Weisheit)", "Poseidon (Meer)", "Apollo (Sonne)"],
            "nordisch": ["Odin (Krieg/Weisheit)", "Thor (Donner)", "Freya (Liebe)", "Loki (Schabernack)"],
            "aegyptisch": ["Ra (Sonne)", "Isis (Magie)", "Anubis (Tod)", "Thoth (Weisheit)"],
            "keltisch": ["Brigid (Schmiedekunst)", "Cernunnos (Natur)", "Morrigan (Krieg)", "Lugh (Licht)"],
            "hindu": ["Brahma (Schöpfung)", "Vishnu (Erhaltung)", "Shiva (Zerstörung)", "Ganesha (Weisheit)"],
            "aztekisch": ["Quetzalcoatl (Wind)", "Tlaloc (Regen)", "Tezcatlipoca (Nacht)", "Xochiquetzal (Liebe)"]
        }

        if mythology in examples:
            for example in examples[mythology]:
                st.write(f"• {example}")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("❌ Abbrechen"):
            # Warum: Abbruch setzt Flow-Zustand zurück und rendert sofort neu
            st.session_state[KEY_CREATION_MODE] = False
            st.session_state[KEY_CREATION_STEP] = 1
            st.rerun()

    with col2:
        if st.button("➡️ Weiter", disabled=not mythology):
            # Warum: Auswahl in Session legen, damit der nächste Schritt sie nutzen kann
            st.session_state[KEY_CREATION_STEP] = 2
            st.session_state["selected_mythology"] = mythology
            st.rerun()


def show_god_creation_step2():
    """
    Schritt 2: Grundinformationen eingeben
    """
    st.write("### Schritt 2: Grundinformationen")
    mythology = st.session_state.get("selected_mythology", "")
    st.write(f"**Gewählte Mythologie:** {MYTHOLOGIES[mythology]['flag']} {MYTHOLOGIES[mythology]['name']}")

    with st.form("god_basic_info"):
        st.write("Definieren Sie die Grundeigenschaften Ihres Gottes:")

        name = st.text_input(
            "Name des Gottes*",
            placeholder="z.B. Thorian, Athenis, Rakor...",
            help="Wählen Sie einen einprägsamen Namen für Ihren Gott"
        )

        domain = st.text_input(
            "Zuständigkeitsbereich*",
            placeholder="z.B. Donner und Sturm, Weisheit und Strategie, Heilung und Medizin...",
            help="Wofür ist Ihr Gott zuständig? Was sind seine Domänen?"
        )

        description = st.text_area(
            "Kurze Beschreibung",
            placeholder="Eine kurze Beschreibung des Gottes, seiner Rolle und Bedeutung...",
            help="Optional: Eine allgemeine Beschreibung Ihres Gottes"
        )

        col1, col2 = st.columns(2)
        with col1:
            if st.form_submit_button("⬅️ Zurück"):
                # Warum: Schritt zurückblättern, um Auswahl zu ändern
                st.session_state[KEY_CREATION_STEP] = 1
                st.rerun()

        with col2:
            if st.form_submit_button("➡️ Weiter", disabled=not (name and domain)):
                # Warum: Eingaben im Session-State sichern; nächster Schritt nutzt sie
                st.session_state["god_name"] = name
                st.session_state["god_domain"] = domain
                st.session_state["god_description"] = description
                st.session_state[KEY_CREATION_STEP] = 3
                st.rerun()


def show_god_creation_step3():
    """
    Schritt 3: Detaillierte Eigenschaften
    """
    st.write("### Schritt 3: Detaillierte Eigenschaften")

    name = st.session_state.get("god_name", "")
    domain = st.session_state.get("god_domain", "")

    st.write(f"**Gott:** {name}")
    st.write(f"**Zuständigkeit:** {domain}")

    with st.form("god_details"):
        st.write("Verleihen Sie Ihrem Gott Tiefe und Persönlichkeit:")

        personality = st.text_area(
            "Persönlichkeit",
            placeholder="z.B. Weise aber ungeduldig, gütig aber streng, temperamentvoll aber gerecht...",
            help="Wie verhält sich Ihr Gott? Was sind seine Charaktereigenschaften?"
        )

        appearance = st.text_area(
            "Aussehen",
            placeholder="z.B. Groß gewachsen mit leuchtenden Augen, trägt einen goldenen Helm...",
            help="Wie sieht Ihr Gott aus? Besondere Merkmale oder Attribute?"
        )

        powers = st.text_area(
            "Kräfte und Fähigkeiten",
            placeholder="z.B. Kontrolle über Blitze, kann die Zukunft vorhersehen, heilt alle Krankheiten...",
            help="Welche besonderen Kräfte und Fähigkeiten besitzt Ihr Gott?"
        )

        background_story = st.text_area(
            "Hintergrundgeschichte",
            placeholder="z.B. Geboren aus dem Chaos, Sohn/Tochter von..., kämpfte in der großen Schlacht...",
            help="Optional: Die Geschichte und Herkunft Ihres Gottes"
        )

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.form_submit_button("⬅️ Zurück"):
                st.session_state[KEY_CREATION_STEP] = 2
                st.rerun()

        with col2:
            if st.form_submit_button("❌ Abbrechen"):
                # Warum: Flow vollständig zurücksetzen und zwischengespeicherte Eingaben entfernen
                st.session_state[KEY_CREATION_MODE] = False
                st.session_state[KEY_CREATION_STEP] = 1
                for key in ["selected_mythology", "god_name", "god_domain", "god_description"]:
                    if key in st.session_state:
                        del st.session_state[key]
                st.rerun()

        with col3:
            if st.form_submit_button("✨ Gott erschaffen", type="primary"):
                god_data = {
                    "name": name,
                    "mythology": st.session_state.get("selected_mythology", ""),
                    "domain": domain,
                    "description": st.session_state.get("god_description", "") or None,
                    "personality": personality or None,
                    "appearance": appearance or None,
                    "powers": powers or None,
                    "background_story": background_story or None
                }

                token = st.session_state.get(KEY_USER_TOKEN)
                created_god = create_god(token, god_data)

                if created_god:
                    st.success(f"🎉 {name} wurde erfolgreich erschaffen!")
                    st.balloons()

                    st.session_state[KEY_CREATION_MODE] = False
                    st.session_state[KEY_CREATION_STEP] = 1
                    for key in ["selected_mythology", "god_name", "god_domain", "god_description"]:
                        if key in st.session_state:
                            del st.session_state[key]

                    st.rerun()
                else:
                    st.error("❌ Fehler beim Erstellen des Gottes. Möglicherweise existiert bereits ein Gott mit diesem Namen.")


def show_chat_page():
    """
    Zeigt die Chat-Seite mit LLM-Integration an.
    """
    st.title("💬 Chat mit Göttern")

    token = st.session_state.get(KEY_USER_TOKEN)

    # Götter für Chat-Auswahl laden
    gods = get_user_gods(token)

    if not gods:
        st.info("Sie haben noch keine Götter erstellt. Erstellen Sie zuerst einen Gott, um mit ihm zu chatten.")
        if st.button("➕ Neuen Gott erstellen"):
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1
            st.rerun()
        return

    # Chat-Interface anzeigen
    col1, col2 = st.columns([1, 3])

    with col1:
        st.subheader("🏛️ Götter auswählen")

        # Gott für Chat auswählen
        selected_god_name = st.selectbox(
            "Mit welchem Gott möchten Sie sprechen?",
            options=[f"{god['name']} ({god['mythology']})" for god in gods],
            key="selected_god_for_chat"
        )

        if selected_god_name:
            selected_god = next(god for god in gods if f"{god['name']} ({god['mythology']})" == selected_god_name)

            st.write("---")
            st.write(f"**{selected_god['name']}**")
            st.write(f"*{selected_god['mythology']}*")
            st.write(f"**Domäne:** {selected_god['domain']}")

            if selected_god.get('personality'):
                st.write(f"**Persönlichkeit:** {selected_god['personality']}")

            # Chats für diesen Gott laden
            god_chats = get_user_chats(token)
            if god_chats:
                god_specific_chats = [chat for chat in god_chats if chat.get('god_id') == selected_god['id']]
            else:
                god_specific_chats = []

            st.write("---")
            st.subheader("📝 Bestehende Chats")

            if god_specific_chats:
                chat_options = [f"{chat['title']}" for chat in god_specific_chats]
                selected_chat_title = st.selectbox(
                    "Chat auswählen:",
                    options=["Neuen Chat erstellen"] + chat_options,
                    key="selected_chat"
                )

                if selected_chat_title != "Neuen Chat erstellen":
                    selected_chat = next(chat for chat in god_specific_chats if chat['title'] == selected_chat_title)
                    st.session_state["current_chat_id"] = selected_chat['id']
                    st.session_state["current_god_id"] = selected_god['id']
                else:
                    # Neuen Chat erstellen
                    with st.form("create_new_chat"):
                        new_chat_title = st.text_input(
                            "Chat-Titel:",
                            placeholder=f"Gespräch mit {selected_god['name']}",
                            value=f"Gespräch mit {selected_god['name']}"
                        )

                        if st.form_submit_button("💬 Chat erstellen"):
                            if new_chat_title:
                                new_chat = create_chat(token, selected_god['id'], new_chat_title)
                                if new_chat:
                                    st.session_state["current_chat_id"] = new_chat['id']
                                    st.session_state["current_god_id"] = selected_god['id']
                                    st.success("Chat erstellt!")
                                    st.rerun()
                                else:
                                    st.error("Fehler beim Erstellen des Chats!")
            else:
                # Neuen Chat erstellen
                with st.form("create_first_chat"):
                    st.write("Erstellen Sie Ihren ersten Chat mit diesem Gott:")
                    new_chat_title = st.text_input(
                        "Chat-Titel:",
                        placeholder=f"Gespräch mit {selected_god['name']}",
                        value=f"Gespräch mit {selected_god['name']}"
                    )

                    if st.form_submit_button("💬 Chat erstellen"):
                        if new_chat_title:
                            new_chat = create_chat(token, selected_god['id'], new_chat_title)
                            if new_chat:
                                st.session_state["current_chat_id"] = new_chat['id']
                                st.session_state["current_god_id"] = selected_god['id']
                                st.success("Chat erstellt!")
                                st.rerun()
                            else:
                                st.error("Fehler beim Erstellen des Chats!")

    with col2:
        st.subheader("💭 Chat-Unterhaltung")

        current_chat_id = st.session_state.get("current_chat_id")
        current_god_id = st.session_state.get("current_god_id")

        if current_chat_id and current_god_id:
            # Chat-Nachrichten laden und anzeigen
            messages = get_chat_messages(token, current_chat_id)
            current_god = next((god for god in gods if god['id'] == current_god_id), None)

            if current_god:
                st.write(f"**Chat mit {current_god['name']} ({current_god['mythology']})**")

                # Chat-Container für Nachrichten
                chat_container = st.container()

                with chat_container:
                    if messages:
                        # Nachrichten anzeigen
                        for message in messages:
                            sender_type = message.get('sender_type', 'user')
                            content = message.get('message', '')
                            timestamp = message.get('created_at', '')

                            if sender_type == 'user':
                                with st.chat_message("user"):
                                    st.write(f"**Sie:** {content}")
                                    st.caption(f"🕐 {timestamp}")
                            else:
                                with st.chat_message("assistant"):
                                    st.write(f"**{current_god['name']}:** {content}")
                                    st.caption(f"🕐 {timestamp}")
                    else:
                        st.info(f"Beginnen Sie Ihr Gespräch mit {current_god['name']}!")

                # Nachricht senden
                st.write("---")

                with st.form("send_message", clear_on_submit=True):
                    user_message = st.text_area(
                        "Ihre Nachricht:",
                        placeholder=f"Schreiben Sie eine Nachricht an {current_god['name']}...",
                        key="user_message_input"
                    )

                    col_send1, col_send2, col_send3 = st.columns([1, 1, 1])

                    with col_send2:
                        send_button = st.form_submit_button("📨 Senden", type="primary")

                    if send_button and user_message.strip():
                        # Benutzer-Nachricht senden
                        sent_message = send_user_message(token, current_chat_id, user_message.strip())

                        if sent_message:
                            # Warum: Für asynchrone LLM-Aufrufe in Streamlit eigenständigen Event-Loop verwenden
                            with st.spinner(f"{current_god['name']} denkt nach..."):
                                try:
                                    # Chat-Historie für Kontext laden
                                    current_messages = get_chat_messages(token, current_chat_id)

                                    # LLM-Antwort über MCP generieren
                                    loop = asyncio.new_event_loop()
                                    asyncio.set_event_loop(loop)

                                    llm_result = loop.run_until_complete(
                                        llm_client.generate_god_response(
                                            token,
                                            current_god_id,
                                            current_chat_id,
                                            user_message.strip(),
                                            current_messages or []
                                        )
                                    )

                                    loop.close()

                                    if llm_result.get("success"):
                                        st.success(f"✨ {current_god['name']} hat geantwortet!")
                                        st.rerun()
                                    else:
                                        st.error(f"Fehler bei der Antwort-Generierung: {llm_result.get('error', 'Unbekannter Fehler')}")

                                except Exception as llm_error:
                                    # logger.exception liefert Stacktrace für Diagnosen
                                    logger.exception(f"LLM-Fehler: {llm_error}")
                                    st.error(f"Fehler bei der KI-Antwort: {llm_error}")
                        else:
                            st.error("Fehler beim Senden der Nachricht!")

        else:
            st.info("Wählen Sie einen Gott und erstellen Sie einen Chat, um zu beginnen.")


def show_how_to_use():
    """
    Zeigt die How-to-Use Anleitung an.
    """
    st.title("❓ How-to-Use - Theogony Anleitung")

    st.write("Willkommen bei Theogony! Diese Anleitung hilft Ihnen dabei, das Beste aus der Anwendung herauszuholen.")

    # Tab-System für verschiedene Bereiche
    tab1, tab2, tab3, tab4 = st.tabs(["🏛️ Götter erstellen", "💬 Chat", "🎯 Tipps", "🔧 Funktionen"])

    with tab1:
        st.subheader("⚡ Götter erstellen")

        st.write("### Schritt-für-Schritt Anleitung:")

        st.write("**1. Mythologie wählen**")
        st.write("- Wählen Sie aus 6 verschiedenen Mythologien")
        st.write("- Jede Mythologie hat ihre eigenen Charakteristika")
        st.write("- Beispiele werden zur Inspiration angezeigt")

        st.write("**2. Grundinformationen**")
        st.write("- **Name:** Wählen Sie einen einprägsamen Namen")
        st.write("- **Domäne:** Wofür ist Ihr Gott zuständig?")
        st.write("- **Beschreibung:** Optional, aber empfohlen")

        st.write("**3. Detaillierte Eigenschaften**")
        st.write("- **Persönlichkeit:** Wie verhält sich Ihr Gott?")
        st.write("- **Aussehen:** Besondere Merkmale oder Attribute")
        st.write("- **Kräfte:** Welche besonderen Fähigkeiten?")
        st.write("- **Hintergrundgeschichte:** Die Herkunft Ihres Gottes")

        with st.expander("💡 Kreativitäts-Tipps für Götter"):
            st.write("- **Einzigartige Domänen:** Nicht nur 'Krieg' oder 'Liebe' - wie wäre es mit 'Vergessene Träume' oder 'Digitale Verbindungen'?")
            st.write("- **Komplexe Persönlichkeiten:** Götter können Widersprüche haben - weise aber ungeduldig, gütig aber streng")
            st.write("- **Moderne Elemente:** Auch antike Götter können moderne Probleme verstehen")
            st.write("- **Schwächen:** Auch Götter haben Grenzen - das macht sie interessanter")

    with tab2:
        st.subheader("💬 Chat mit Göttern")

        st.write("### So funktioniert der Chat:")

        st.write("**1. Gott auswählen**")
        st.write("- Wählen Sie einen Ihrer erstellten Götter aus")
        st.write("- Sehen Sie dessen Eigenschaften in der Seitenleiste")

        st.write("**2. Chat erstellen oder auswählen**")
        st.write("- Erstellen Sie einen neuen Chat oder wählen Sie einen bestehenden")
        st.write("- Jeder Chat hat eine eigene Historie")

        st.write("**3. Unterhaltung führen**")
        st.write("- Schreiben Sie Ihre Nachricht in das Textfeld")
        st.write("- Der Gott antwortet basierend auf seiner Persönlichkeit")
        st.write("- Die KI berücksichtigt die Chat-Historie")

        with st.expander("🗣️ Chat-Tipps"):
            st.write("- **Direkte Ansprache:** Sprechen Sie den Gott direkt an")
            st.write("- **Offene Fragen:** Fragen Sie nach Meinungen, Geschichten oder Ratschlägen")
            st.write("- **Rollenspiel:** Versetzen Sie sich in die mythologische Welt")
            st.write("- **Geduld:** Komplexe Antworten brauchen etwas Zeit")

    with tab3:
        st.subheader("🎯 Tipps für beste Ergebnisse")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**✅ Do's:**")
            st.write("- Detaillierte Götterbeschreibungen erstellen")
            st.write("- Klare, spezifische Fragen stellen")
            st.write("- Den mythologischen Kontext respektieren")
            st.write("- Geduldig auf Antworten warten")
            st.write("- Verschiedene Gesprächsthemen ausprobieren")

        with col2:
            st.write("**❌ Don'ts:**")
            st.write("- Zu kurze oder unspezifische Beschreibungen")
            st.write("- Unhöfliche oder unangemessene Nachrichten")
            st.write("- Zu viele Chats gleichzeitig führen")
            st.write("- Erwarten, dass Götter alles wissen")
            st.write("- Die Persönlichkeit des Gottes ignorieren")

    with tab4:
        st.subheader("🔧 Verfügbare Funktionen")

        st.write("### Navigation:")
        st.write("- **🏠 Startseite:** Überblick und Schnellzugriff")
        st.write("- **⚡ Meine Götter:** Götter verwalten und erstellen")
        st.write("- **💬 Chat:** Mit Göttern kommunizieren")
        st.write("- **❓ How-to-Use:** Diese Anleitung")
        st.write("- **👤 Account:** Kontoverwaltung")

        st.write("### Götter-Management:")
        st.write("- **Erstellen:** 3-Schritt-Prozess mit Anleitung")
        st.write("- **Anzeigen:** Übersicht aller Ihrer Götter")
        st.write("- **Löschen:** Götter dauerhaft entfernen")
        st.write("- **Chat-Zugriff:** Direkt aus der Götter-Liste")

        st.write("### Chat-Features:")
        st.write("- **Multiple Chats:** Verschiedene Gespräche pro Gott")
        st.write("- **Chat-Historie:** Alle Nachrichten werden gespeichert")
        st.write("- **KI-Integration:** Intelligente, kontextuelle Antworten")
        st.write("- **Echtzeit:** Sofortige Antworten des Gottes")

        with st.expander("🔮 Geplante Features"):
            st.write("- **Erweiterte Götter-Editierung**")
            st.write("- **Götter-zu-Götter Gespräche**")
            st.write("- **Export von Chat-Historien**")
            st.write("- **Erweiterte Mythologie-Integration**")

def show_account_page(user_info: Dict[str, Any]):
    """
    Zeigt die Account-Management-Seite an.
    """
    st.title("👤 Account-Verwaltung")

    st.write(f"**Benutzername:** {user_info['username']}")
    st.write(f"**Account erstellt:** {user_info.get('created_at', 'Unbekannt')}")

    # Statistiken
    token = st.session_state.get(KEY_USER_TOKEN)
    gods = get_user_gods(token)
    chats = get_user_chats(token)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Erstellte Götter", len(gods) if gods else 0)

    with col2:
        st.metric("Aktive Chats", len(chats) if chats else 0)

    with col3:
        total_messages = 0
        if chats:
            for chat in chats:
                messages = get_chat_messages(token, chat['id'])
                if messages:
                    total_messages += len(messages)
        st.metric("Gesendete Nachrichten", total_messages)

    st.write("---")

    # Account-Aktionen
    st.subheader("⚙️ Account-Aktionen")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Passwort ändern**")
        st.write("Derzeit nicht verfügbar. Kontaktieren Sie den Administrator.")

    with col2:
        st.write("**Account löschen**")
        if st.button("🗑️ Account dauerhaft löschen", type="secondary"):
            st.session_state["show_delete_confirmation"] = True

    # Account-Löschung Bestätigung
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
                if delete_user_account(token):
                    st.success("Account wurde gelöscht. Auf Wiedersehen!")
                    # Session-State zurücksetzen
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.rerun()
                else:
                    st.error("Fehler beim Löschen des Accounts!")
