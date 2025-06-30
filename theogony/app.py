import streamlit as st
import requests
import os
from typing import Dict, Optional, Any, List
from loguru import logger

from config import (
    API_BASE_URL,
    SESSION_KEYS,
    LOGGING_CONFIG,
    MYTHOLOGIES,
    get_kubernetes_config
)

k8s_config = get_kubernetes_config()
if "api_base_url" in k8s_config:
    API_BASE_URL = k8s_config["api_base_url"]
    logger.info(f"Verwende Kubernetes API-URL: {API_BASE_URL}")

logs_dir = os.path.dirname(LOGGING_CONFIG["theogony"]["log_file"])
if not os.path.exists(logs_dir) and logs_dir != '':
    os.makedirs(logs_dir)

logger.add(
    LOGGING_CONFIG["theogony"]["log_file"],
    rotation=LOGGING_CONFIG["theogony"]["rotation"],
    level=LOGGING_CONFIG["theogony"]["level"]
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

    Diese Funktion sendet eine Authentifizierungsanfrage an das Backend
    und gibt das erhaltene JWT-Token zurück, wenn die Anmeldung erfolgreich war.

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
    except Exception as e:
        logger.error(f"Fehler bei der Authentifizierung: {e}")
        return None

def register_user(username: str, password: str) -> bool:
    """
    Registriert einen neuen Benutzer.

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
    except Exception as e:
        logger.error(f"Fehler bei der Registrierung: {e}")
        return False

def get_current_user(token: str) -> Optional[Dict[str, Any]]:
    """
    Holt die Informationen des aktuell angemeldeten Benutzers.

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
    except Exception as e:
        logger.error(f"Fehler beim Abrufen der Benutzerinformationen: {e}")
        return None

def delete_user_account(token: str) -> bool:
    """
    Löscht das Benutzerkonto des aktuell angemeldeten Benutzers.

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
    except Exception as e:
        logger.error(f"Fehler beim Löschen des Benutzerkontos: {e}")
        return False

def get_user_gods(token: str) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Götter des angemeldeten Benutzers.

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
    except Exception as e:
        logger.error(f"Fehler beim Abrufen der Götter: {e}")
        return None

def create_god(token: str, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Erstellt einen neuen Gott.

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
    except Exception as e:
        logger.error(f"Fehler beim Erstellen des Gottes: {e}")
        return None

def update_god(token: str, god_id: str, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Aktualisiert einen bestehenden Gott.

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
    except Exception as e:
        logger.error(f"Fehler beim Aktualisieren des Gottes: {e}")
        return None

def delete_god(token: str, god_id: str) -> bool:
    """
    Löscht einen Gott.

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
    except Exception as e:
        logger.error(f"Fehler beim Löschen des Gottes: {e}")
        return False

def show_login_page():
    """
    Zeigt die Login-Seite an.

    Diese Funktion rendert das Login-Formular und behandelt sowohl die Anmeldung
    als auch die Registrierung neuer Benutzer.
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

    Diese Funktion rendert die Hauptnavigation und den Inhalt der Anwendung
    basierend auf der aktuellen Seitenauswahl.
    """
    token = st.session_state.get(KEY_USER_TOKEN)
    user_info = get_current_user(token)

    if not user_info:
        st.error("Sitzung abgelaufen. Bitte melden Sie sich erneut an.")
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
            st.session_state[KEY_CREATION_MODE] = True
            st.session_state[KEY_CREATION_STEP] = 1

    with col2:
        st.subheader("💬 Chat")
        st.write("Sprechen Sie mit Ihren erschaffenen Göttern.")
        if st.button("Chat öffnen", key="home_open_chat"):
            pass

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
                            st.session_state[KEY_SELECTED_GOD] = god['id']
                            st.info("Chat-Funktion wird bald verfügbar sein!")
        else:
            st.info("Sie haben noch keine Götter erstellt.")
            st.write("Erschaffen Sie Ihren ersten mythologischen Gott!")

        if st.button("➕ Neuen Gott erstellen", type="primary"):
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
            st.session_state[KEY_CREATION_MODE] = False
            st.session_state[KEY_CREATION_STEP] = 1
            st.rerun()

    with col2:
        if st.button("➡️ Weiter", disabled=not mythology):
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
                st.session_state[KEY_CREATION_STEP] = 1
                st.rerun()

        with col2:
            if st.form_submit_button("➡️ Weiter", disabled=not (name and domain)):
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

def main():
    """
    Hauptfunktion der Streamlit-Anwendung.

    Diese Funktion steuert den Anwendungsfluss basierend auf dem
    Authentifizierungsstatus des Benutzers.
    """
    st.set_page_config(
        page_title="Theogony",
        page_icon="🏛️",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    if KEY_USER_TOKEN not in st.session_state:
        show_login_page()
    else:
        show_main_app()

if __name__ == "__main__":
    main()
