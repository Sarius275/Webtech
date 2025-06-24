import streamlit as st
import requests
import os
from typing import Dict, List, Optional, Any
from loguru import logger
import importlib.util

# Absoluter Pfad zur config.py im Hauptverzeichnis
config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'config.py'))

# Dynamischer Import der Konfigurationsdatei
spec = importlib.util.spec_from_file_location("config", config_path)
config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config)

# Importiere die benötigten Konfigurationsvariablen
API_BASE_URL = config.API_BASE_URL
SESSION_KEYS = config.SESSION_KEYS
LOGGING_CONFIG = config.LOGGING_CONFIG
MYTHOLOGIES = config.MYTHOLOGIES
get_kubernetes_config = config.get_kubernetes_config

# Kubernetes-Konfiguration einbinden, falls vorhanden
k8s_config = get_kubernetes_config()
if "api_base_url" in k8s_config:
    API_BASE_URL = k8s_config["api_base_url"]
    logger.info(f"Verwende Kubernetes API-URL: {API_BASE_URL}")

# Erstelle das Logs-Verzeichnis, falls es nicht existiert
logs_dir = os.path.dirname(LOGGING_CONFIG["frontend"]["log_file"])
if not os.path.exists(logs_dir) and logs_dir != '':
    os.makedirs(logs_dir)

# Logging-Konfiguration mit der Frontend-spezifischen Konfiguration
logger.add(
    LOGGING_CONFIG["frontend"]["log_file"],
    rotation=LOGGING_CONFIG["frontend"]["rotation"],
    level=LOGGING_CONFIG["frontend"]["level"]
)
logger.info(f"API-Basis-URL auf {API_BASE_URL} konfiguriert")

# Session-State-Schlüssel aus der zentralen Konfiguration verwenden
KEY_USER_TOKEN = SESSION_KEYS["USER_TOKEN"]
KEY_SHOW_HOW_TO = SESSION_KEYS["SHOW_HOW_TO"]
KEY_SELECTED_GOD = SESSION_KEYS["SELECTED_GOD"]
KEY_CREATION_MODE = SESSION_KEYS["CREATION_MODE"]
KEY_CREATION_STEP = SESSION_KEYS["CREATION_STEP"]

# Hilfsfunktionen
def authenticate_user(username: str, password: str) -> Optional[str]:
    """
    Authentifiziert einen Benutzer mit Benutzername und Passwort.

    Diese Funktion sendet eine Authentifizierungsanfrage an das Backend
    und gibt das erhaltene JWT-Token zurück, wenn die Anmeldung erfolgreich war.

    Args:
        username: Benutzername für die Anmeldung
        password: Passwort für die Anmeldung

    Returns:
        Optional[str]: Das JWT-Token bei erfolgreicher Anmeldung oder None bei Fehler
    """
    logger.info(f"Authentifizierungsversuch für Benutzer: {username}")
    login_response = requests.post(f"{API_BASE_URL}/auth/login", json={"username": username, "password": password})

    if login_response.status_code == 200:
        logger.info(f"Benutzer {username} erfolgreich authentifiziert")
        return login_response.json()["access_token"]

    logger.warning(f"Authentifizierung fehlgeschlagen für Benutzer: {username}")
    return None


def register_user(username: str, password: str) -> Optional[str]:
    """
    Registriert einen neuen Benutzer.

    Diese Funktion sendet eine Registrierungsanfrage an das Backend und gibt
    bei Erfolg ein JWT-Token zurück.

    Args:
        username: Der gewünschte Benutzername (muss eindeutig sein)
        password: Das gewählte Passwort

    Returns:
        Optional[str]: Das JWT-Token bei erfolgreicher Registrierung oder None bei Fehler
    """
    logger.info(f"Registrierungsversuch für Benutzer: {username}")
    try:
        registration_response = requests.post(f"{API_BASE_URL}/auth/register", json={"username": username, "password": password})

        if registration_response.status_code == 201:
            logger.info(f"Benutzer {username} erfolgreich registriert")
            # Nach erfolgreicher Registrierung automatisch anmelden
            return authenticate_user(username, password)
        elif registration_response.status_code == 409:
            logger.warning(f"Registrierung fehlgeschlagen: Benutzername {username} bereits vergeben")
            return None
        else:
            logger.error(f"Registrierung fehlgeschlagen: Status {registration_response.status_code}")
            return None
    except requests.RequestException as e:
        logger.error(f"Fehler bei der Registrierung: {e}")
        return None


def fetch_gods(auth_token: str) -> List[Dict[str, Any]]:
    """
    Ruft die Liste der Götter des Benutzers vom Backend ab.

    Diese Funktion verwendet das JWT-Token des authentifizierten Benutzers,
    um alle seine erstellten Götter abzurufen.

    Args:
        auth_token: Das JWT-Token des authentifizierten Benutzers

    Returns:
        List[Dict[str, Any]]: Eine Liste von Götter-Objekten oder eine leere Liste bei Fehler
    """
    logger.info("Abrufen der Götterliste vom Backend")
    auth_headers = {"Authorization": f"Bearer {auth_token}"}
    gods_response = requests.get(f"{API_BASE_URL}/gods", headers=auth_headers)

    if gods_response.status_code == 200:
        gods_data = gods_response.json()
        logger.info(f"{len(gods_data)} Götter erfolgreich abgerufen")
        return gods_data

    logger.error(f"Fehler beim Abrufen der Götter: Status {gods_response.status_code}")
    return []


def fetch_chat_history(god_id: int, auth_token: str) -> List[Dict[str, str]]:
    """
    Ruft die Chathistorie einer bestimmten Gottheit ab.

    Diese Funktion lädt den Chatverlauf zwischen dem Benutzer und einer
    spezifischen Gottheit vom Backend.

    Args:
        god_id: Die ID der Gottheit, deren Chatverlauf abgerufen werden soll
        auth_token: Das JWT-Token des authentifizierten Benutzers

    Returns:
        List[Dict[str, str]]: Liste von Chat-Einträgen mit Benutzer- und Bot-Nachrichten
    """
    logger.info(f"Abrufen des Chatverlaufs für Gottheit ID: {god_id}")
    auth_headers = {"Authorization": f"Bearer {auth_token}"}
    chat_history_response = requests.get(f"{API_BASE_URL}/gods/{god_id}/chat", headers=auth_headers)

    if chat_history_response.status_code == 200:
        chat_data = chat_history_response.json()
        logger.info(f"{len(chat_data)} Chat-Nachrichten für Gottheit {god_id} geladen")
        return chat_data

    logger.error(f"Fehler beim Abrufen des Chatverlaufs für Gottheit {god_id}: Status {chat_history_response.status_code}")
    return []


def send_message(god_id: int, message: str, auth_token: str) -> Dict[str, str]:
    """
    Sendet eine Nachricht an eine Gottheit und erhält die Antwort.

    Diese Funktion sendet eine Benutzernachricht an eine spezifische Gottheit
    und gibt die Antwort des LLMs zurück.

    Args:
        god_id: Die ID der Gottheit, an die die Nachricht gesendet wird
        message: Die vom Benutzer eingegebene Nachricht
        auth_token: Das JWT-Token des authentifizierten Benutzers

    Returns:
        Dict[str, str]: Die Antwort der Gottheit mit mindestens einem "reply"-Feld
    """
    logger.info(f"Senden einer Nachricht an Gottheit ID {god_id}: '{message}'")
    auth_headers = {"Authorization": f"Bearer {auth_token}"}
    message_response = requests.post(
        f"{API_BASE_URL}/gods/{god_id}/chat",
        headers=auth_headers,
        json={"message": message}
    )

    if message_response.status_code == 200:
        response_data = message_response.json()
        logger.info(f"Antwort von Gottheit {god_id} erhalten")
        return response_data

    logger.error(f"Fehler beim Senden der Nachricht an Gottheit {god_id}: Status {message_response.status_code}")
    return {"reply": "Fehler bei der Anfrage."}


def create_new_god(name: str, mythology: str, auth_token: str) -> Optional[Dict[str, Any]]:
    """
    Erstellt eine neue Gottheit mit grundlegenden Informationen.

    Diese Funktion sendet einen Erstellungsauftrag für eine neue Gottheit
    an das Backend mit den grundlegenden Attributen (Name und Mythologie).

    Args:
        name: Der Name der zu erstellenden Gottheit
        mythology: Die Mythologie, zu der die Gottheit gehört
        auth_token: Das JWT-Token des authentifizierten Benutzers

    Returns:
        Optional[Dict[str, Any]]: Die neu erstellte Gottheit als Objekt oder None bei Fehler
    """
    logger.info(f"Erstellen einer neuen Gottheit: {name} ({mythology})")
    auth_headers = {"Authorization": f"Bearer {auth_token}"}
    payload = {"name": name, "mythology": mythology}
    god_creation_response = requests.post(f"{API_BASE_URL}/gods", headers=auth_headers, json=payload)

    if god_creation_response.status_code == 201:
        new_god_data = god_creation_response.json()
        logger.info(f"Gottheit erfolgreich erstellt: ID {new_god_data.get('id', 'unbekannt')}")
        return new_god_data

    logger.error(f"Fehler beim Erstellen der Gottheit {name}: Status {god_creation_response.status_code}")
    return None


def start_god_creation_dialog(god_data: Dict[str, Any]) -> None:
    """
    Startet den interaktiven Dialog zur Erstellung einer Gottheit.

    Diese Funktion setzt den Session-State für den Erstellungsmodus und
    den ausgewählten Gott, damit der Chat-Dialog mit dem LLM beginnen kann.

    Args:
        god_data: Die Daten der neu erstellten Gottheit
    """
    logger.info(f"Starte interaktiven Erstellungsdialog für Gottheit ID: {god_data.get('id')}")

    # Setze den Session-State
    st.session_state[KEY_CREATION_MODE] = True
    st.session_state[KEY_CREATION_STEP] = 1
    st.session_state[KEY_SELECTED_GOD] = god_data

    # Initialer Systemnachricht für das LLM
    initial_message = {
        "user_message": "_Systemanfrage: Beginne den Götter-Erstellungsdialog_",
        "bot_reply": f"Willkommen! Ich bin {god_data['name']}, eine Gottheit aus der {god_data['mythology']}en Mythologie. Lass uns gemeinsam meine Geschichte und Kräfte definieren. Was für Eigenschaften und Zuständigkeitsbereiche möchtest du mir geben?"
    }

    # Hier würde man normalerweise die Nachricht an das Backend senden
    # Für jetzt simulieren wir die erste Nachricht im Chat-Verlauf
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = {}

    god_id = god_data.get('id')
    if god_id:
        st.session_state.chat_history[god_id] = [initial_message]


# Streamlit UI
st.set_page_config(page_title="Theogony", layout="wide")
st.title("🧬 Theogony – Erschaffe deine eigene Gottheit")

# Login
if KEY_USER_TOKEN not in st.session_state:
    st.session_state[KEY_USER_TOKEN] = None
    # Flag für die Anzeige des How-to-Use beim ersten Start
    st.session_state[KEY_SHOW_HOW_TO] = True

if st.session_state[KEY_USER_TOKEN] is None:
    # How-to-Use Anleitung für neue Benutzer
    with st.expander("ℹ️ Wie funktioniert Theogony?", expanded=True):
        st.markdown("""
        ### Willkommen bei Theogony!
        
        Theogony ermöglicht dir, deine eigene mythologische Gottheit zu erschaffen und mit ihr zu interagieren.
        
        **So funktioniert es:**
        1. **Registriere dich oder logge dich ein** - Starte mit deinem persönlichen Konto
        2. **Erschaffe eine Gottheit** - Lass dich vom System durch den Erschaffungsprozess führen
        3. **Interagiere mit deiner Gottheit** - Führe Gespräche und erfahre mehr über ihre Mythologie
        4. **Verwalte deine Gottheiten** - Erschaffe mehrere Götter aus verschiedenen Mythologien
        
        Theogony nutzt fortschrittliche KI-Technologie, um ein authentisches und einzigartiges Erlebnis zu bieten.
        Deine Götter lernen dich besser kennen, je mehr du mit ihnen interagierst!
        """)

    # Tabs für Login und Registrierung
    login_tab, register_tab = st.tabs(["Login", "Registrieren"])

    # Login-Tab
    with login_tab:
        with st.form("login_form"):
            login_username = st.text_input("Benutzername", key="login_username")
            login_password = st.text_input("Passwort", type="password", key="login_password")
            login_submitted = st.form_submit_button("Login")

            if login_submitted:
                if not login_username or not login_password:
                    st.error("Bitte gib Benutzername und Passwort ein.")
                else:
                    received_token = authenticate_user(login_username, login_password)
                    if received_token:
                        st.session_state[KEY_USER_TOKEN] = received_token
                        st.success("Login erfolgreich!")
                        st.experimental_rerun()
                    else:
                        st.error("Login fehlgeschlagen. Bitte überprüfe deine Daten.")

    # Registrierungs-Tab
    with register_tab:
        with st.form("register_form"):
            register_username = st.text_input("Benutzername", key="register_username")
            register_password = st.text_input("Passwort", type="password", key="register_password")
            register_password_confirm = st.text_input("Passwort bestätigen", type="password", key="register_password_confirm")

            # Hinweis zu den Anforderungen
            st.caption("Der Benutzername muss eindeutig sein und mindestens 3 Zeichen lang sein.")
            st.caption("Das Passwort muss mindestens 8 Zeichen lang sein.")

            register_submitted = st.form_submit_button("Registrieren")

            if register_submitted:
                # Validierung der Eingaben
                validation_error = False

                if len(register_username) < 3:
                    st.error("Der Benutzername muss mindestens 3 Zeichen lang sein.")
                    validation_error = True

                if len(register_password) < 8:
                    st.error("Das Passwort muss mindestens 8 Zeichen lang sein.")
                    validation_error = True

                if register_password != register_password_confirm:
                    st.error("Die Passwörter stimmen nicht überein.")
                    validation_error = True

                if not validation_error:
                    with st.spinner("Registrierung wird verarbeitet..."):
                        received_token = register_user(register_username, register_password)
                        if received_token:
                            st.session_state[KEY_USER_TOKEN] = received_token
                            st.success("Registrierung erfolgreich! Du wirst automatisch eingeloggt...")
                            st.experimental_rerun()
                        else:
                            st.error("Registrierung fehlgeschlagen. Der Benutzername ist möglicherweise bereits vergeben.")
else:
    current_token = st.session_state[KEY_USER_TOKEN]

    # Seitenleiste: Götterverwaltung
    st.sidebar.header("🧝‍♂️ Deine Götter")
    gods = fetch_gods(current_token)
    god_names = [f"{god['name']} ({god['mythology']})" for god in gods]

    # Götter-Auswahl nur anzeigen, wenn wir nicht im Erstellungsmodus sind
    selected_god = None
    if god_names and KEY_CREATION_MODE not in st.session_state:
        selected = st.sidebar.selectbox("Wähle einen Gott", options=god_names)
        selected_god = next((g for g in gods if f"{g['name']} ({g['mythology']})" == selected), None)
        if selected_god:
            st.session_state[KEY_SELECTED_GOD] = selected_god
    # Falls ein Gott im Session-State ist (z.B. nach Erstellung), diesen verwenden
    elif KEY_SELECTED_GOD in st.session_state:
        selected_god = st.session_state[KEY_SELECTED_GOD]

    # How-to-Use Anleitung im Hauptbereich, wenn kein Gott ausgewählt ist
    if not selected_god and len(gods) > 0 and KEY_CREATION_MODE not in st.session_state:
        st.info("👈 Wähle einen deiner Götter aus der Seitenleiste aus, um mit ihm zu chatten.")
    elif not selected_god and KEY_CREATION_MODE not in st.session_state:
        st.info("Du hast noch keine Götter erschaffen. Klicke auf 'Neuen Gott erstellen' in der Seitenleiste, um zu beginnen!")
        with st.expander("ℹ️ So erschaffst du deinen ersten Gott", expanded=True):
            st.markdown("""
            ### Erstelle deine Gottheit
            
            1. Klicke auf **➕ Neuen Gott erstellen** in der Seitenleiste.
            2. Gib deiner Gottheit einen einzigartigen Namen.
            3. Wähle eine Mythologie aus oder erschaffe eine eigene.
            4. Nach der Erstellung kannst du im Chat mit deiner Gottheit interagieren und mehr über ihre Eigenschaften erfahren.
            
            **Tipp:** Wenn du auf "Erstellen" klickst, wird ein interaktiver Dialog mit deiner neuen Gottheit beginnen,
            in dem du weitere Details zu deiner Gottheit festlegen kannst.
            """)

    # Gott-Erstellungs-Formular
    with st.sidebar.expander("➕ Neuen Gott erstellen"):
        new_name = st.text_input("Gottesname")
        new_myth = st.selectbox("Mythologie", ["Griechisch", "Römisch", "Nordisch", "Ägyptisch", "Frei"])
        if st.button("Erstellen"):
            created_god = create_new_god(new_name, new_myth, current_token)
            if created_god:
                # Starte den interaktiven Dialog zur Gottheit-Erstellung
                start_god_creation_dialog(created_god)
                st.success(f"Gott '{new_name}' wurde erstellt. Du wirst zum Chat-Dialog weitergeleitet...")
                st.experimental_rerun()
            else:
                st.error("Fehler beim Erstellen des Gottes.")

    # Konto-Löschung
    with st.sidebar.expander("⚠️ Konto löschen"):
        if st.button("Account dauerhaft löschen"):
            confirm = st.checkbox("Ich bin mir sicher.")
            if confirm:
                delete_headers = {"Authorization": f"Bearer {current_token}"}
                account_delete_response = requests.delete(f"{API_BASE_URL}/users/me", headers=delete_headers)
                if account_delete_response.status_code == 204:
                    st.success("Dein Konto wurde gelöscht.")
                    st.session_state.user_token = None
                    st.experimental_rerun()
                else:
                    st.error("Fehler beim Löschen des Kontos.")
    # Chatfenster
    if selected_god:
        st.subheader(f"💬 Chat mit {selected_god['name']} ({selected_god['mythology']})")

        # Im Erstellungsmodus den passenden Kontext als Info anzeigen
        if KEY_CREATION_MODE in st.session_state and st.session_state[KEY_CREATION_MODE]:
            creation_step = st.session_state.get(KEY_CREATION_STEP, 1)

            if creation_step == 1:
                st.info("Du erstellst gerade eine neue Gottheit. Beantworte die Fragen, um die Gottheit zu definieren.")
            elif creation_step == 2:
                st.info("Großartig! Jetzt geht es um die Kräfte und Fähigkeiten deiner Gottheit.")
            elif creation_step == 3:
                st.info("Fast fertig! Definiere noch die Beziehungen zu anderen Göttern und die wichtigsten Mythen.")
            else:
                st.info("Gestalte deine Gottheit weiter im Dialog. Du kannst jederzeit Fragen stellen oder Änderungen vornehmen.")

        # Chat-Historie anzeigen
        if "chat_history" in st.session_state and selected_god.get('id') in st.session_state.chat_history:
            # Verwende die lokale Chat-Historie während der Entwicklung
            chat_history = st.session_state.chat_history[selected_god['id']]
        else:
            # Sobald das Backend verfügbar ist, rufe hier die echte Chat-Historie ab
            chat_history = fetch_chat_history(selected_god["id"], current_token)

        # Zeige den Chat-Verlauf
        for entry in chat_history:
            st.markdown(f"**Du**: {entry['user_message']}")
            st.markdown(f"**{selected_god['name']}**: {entry['bot_reply']}")

        user_input = st.text_input("Nachricht eingeben", key="chat_input")
        if st.button("Senden"):
            if user_input:
                # Füge die Nachricht zur lokalen Chat-Historie hinzu
                if "chat_history" not in st.session_state:
                    st.session_state.chat_history = {}

                if selected_god.get('id') not in st.session_state.chat_history:
                    st.session_state.chat_history[selected_god['id']] = []

                # Hier später mit dem Backend kommunizieren
                chat_message_response = {"reply": "Das Backend ist noch nicht implementiert. Deine Nachricht wurde empfangen."}

                # Für Entwicklungszwecke simulieren wir eine Antwort
                if st.session_state.get(KEY_CREATION_MODE, False):
                    creation_step = st.session_state.get(KEY_CREATION_STEP, 1)
                    if "zuständig" in user_input.lower() or "bereich" in user_input.lower():
                        chat_message_response["reply"] = f"Als {selected_god['name']} werde ich der Gott/die Göttin für {user_input} sein. Welche Symbole oder heiligen Tiere sollen mit mir assoziiert werden?"
                        st.session_state[KEY_CREATION_STEP] = 2
                    elif "symbol" in user_input.lower() or "tier" in user_input.lower():
                        chat_message_response["reply"] = f"Perfekt! Meine Symbole werden {user_input} sein. Habe ich Verbindungen zu anderen Göttern? Bin ich mit jemandem verwandt oder verfeindet?"
                        st.session_state[KEY_CREATION_STEP] = 3
                    elif "verwandt" in user_input.lower() or "beziehung" in user_input.lower():
                        chat_message_response["reply"] = f"Ich verstehe meine göttlichen Beziehungen nun: {user_input}. Deine Gottheit ist jetzt vollständig definiert! Du kannst weiterhin mit mir interagieren und mehr Details zu meiner Mythologie entwickeln."
                        st.session_state[KEY_CREATION_MODE] = False
                    else:
                        chat_message_response["reply"] = f"Ich habe verstanden: {user_input}. Erzähl mir mehr über meine göttlichen Bereiche und wofür ich zuständig sein soll."
                else:
                    chat_message_response["reply"] = f"Als {selected_god['name']} antworte ich auf deine Nachricht: '{user_input}'. Sobald das Backend implementiert ist, werde ich intelligentere Antworten geben können."

                # Füge die Konversation zur Chat-Historie hinzu
                st.session_state.chat_history[selected_god['id']].append({
                    "user_message": user_input,
                    "bot_reply": chat_message_response["reply"]
                })
                st.experimental_rerun()

    st.sidebar.markdown("---")
    if st.sidebar.button("Logout"):
        # Zurücksetzen des Session-States
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.experimental_rerun()
