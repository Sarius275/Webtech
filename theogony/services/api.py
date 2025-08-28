"""
HTTP-API-Client für das Frontend.

Warum/Wofür: Bündelt alle REST-Aufrufe an das Backend für eine klare Trennung
vom UI-Code und einheitliches Logging/Fehlerhandling.
"""
from typing import Dict, Optional, Any, List
from uuid import UUID
import json
import requests
from loguru import logger
from theogony import config as cfg


class UUIDEncoder(json.JSONEncoder):
    """
    JSON-Encoder, der UUID-Objekte automatisch in Strings konvertiert.

    Verwendet für POST/PUT-Requests, um Backend-Kompatibilität sicherzustellen.
    """

    def default(self, obj):
        if isinstance(obj, UUID):
            return str(obj)
        return super().default(obj)


def _post_json(url: str, payload: dict, headers: dict, timeout: int = 30) -> requests.Response:
    """
    Führt einen POST-Request mit JSON-Payload aus.

    Args:
        url (str): Ziel-URL.
        payload (dict): Dictionary, das als JSON gesendet wird.
        headers (dict): HTTP-Header.
        timeout (int, optional): Timeout in Sekunden. Standard ist 30.

    Returns:
        requests.Response: Response-Objekt.
    """
    logger.info(f"data: {json.dumps(payload, cls=UUIDEncoder)}")
    return requests.post(
        url,
        data=json.dumps(payload, cls=UUIDEncoder),
        headers={**headers, "Content-Type": "application/json"},
        timeout=timeout
    )


def login_user(username: str, password: str) -> Optional[str]:
    """
    Authentifiziert einen Benutzer und liefert ein JWT-Token zurück.

    Args:
        username (str): Benutzername.
        password (str): Passwort.

    Returns:
        Optional[str]: JWT-Token bei Erfolg, sonst None.
    """
    try:
        response = requests.post(
            f"{cfg.API_BASE_URL}/api/v1/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30,
        )
        if response.status_code == 200:
            token_data = response.json()
            token = token_data["token"]["access_token"]
            logger.info(f"Benutzer {username} erfolgreich authentifiziert")
            return token
        logger.warning(f"Authentifizierung fehlgeschlagen: {response.status_code}")
        return None
    except Exception as exc:
        logger.exception(f"Fehler bei Authentifizierung: {exc}")
        return None


def register_user(username: str, password: str) -> bool:
    """
    Registriert einen neuen Benutzer.

    Args:
        username (str): Gewünschter Benutzername.
        password (str): Gewünschtes Passwort.

    Returns:
        bool: True bei Erfolg, sonst False.
    """
    try:
        response = requests.post(
            f"{cfg.API_BASE_URL}/api/v1/auth/register",
            json={"username": username, "password": password},
            timeout=30,
        )
        if response.status_code == 201:
            logger.info(f"Benutzer {username} registriert")
            return True
        logger.warning(f"Registrierung fehlgeschlagen: {response.status_code}")
        return False
    except Exception as exc:
        logger.exception(f"Fehler bei Registrierung: {exc}")
        return False


def get_current_user(token: str) -> Optional[Dict[str, Any]]:
    """
    Holt Informationen des aktuell angemeldeten Benutzers.

    Args:
        token (str): JWT-Token.

    Returns:
        Optional[Dict[str, Any]]: Benutzerinformationen oder None bei Fehler.
    """
    try:
        logger.info(f"Aktuellen Benutzer {token} suchen")
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Benutzer {token} gefunden")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Laden des Benutzers: {exc}")
        return None


def change_password(token: str, current_password: str, new_password: str) -> bool:
    """
    Ändert das Passwort des aktuell angemeldeten Benutzers.

    Args:
        token (str): JWT-Token.
        current_password (str): Aktuelles Passwort.
        new_password (str): Neues Passwort.

    Returns:
        bool: True bei Erfolg, sonst False.
    """
    try:
        logger.info(f"Passwort ändern für: {token}")
        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/users/me/password",
            headers={"Authorization": f"Bearer {token}"},
            json={"current_password": current_password, "new_password": new_password},
            timeout=30,
        )
        logger.info(f"Passwort für {token} erfolgreich geändert")
        return response.status_code == 200
    except Exception as exc:
        logger.exception(f"Fehler beim Ändern des Passworts: {exc}")
        return False


def change_username(token: str, new_username: str) -> bool:
    """
    Ändert den Benutzernamen des aktuell angemeldeten Benutzers.

    Args:
        token (str): JWT-Token.
        new_username (str): Neuer Benutzername.

    Returns:
        bool: True bei Erfolg, sonst False.
    """
    try:
        logger.info(f"Benutzername ändern für: {token}")
        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/users/me/username",
            headers={"Authorization": f"Bearer {token}"},
            json={"username": new_username},
            timeout=30,
        )
        logger.info(f"Benutzername für {token} erfolgreich geändert zu {new_username}")
        return response.status_code == 200
    except Exception as exc:
        logger.exception(f"Fehler beim Ändern des Benutzernamens: {exc}")
        return False


def delete_user_account(token: str) -> bool:
    """
    Löscht den aktuellen Benutzeraccount.

    Args:
        token (str): JWT-Token.

    Returns:
        bool: True bei erfolgreicher Löschung, sonst False.
    """
    try:
        logger.info(f"Benutzeraccount löschen für: {token}")
        response = requests.delete(
            f"{cfg.API_BASE_URL}/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        logger.info(f"Benutzeraccount für {token} erfolgreich gelöscht")
        return response.status_code == 204
    except Exception as exc:
        logger.exception(f"Fehler beim Löschen des Accounts: {exc}")
        return False


def get_user_gods(token: str) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Götter, die einem Benutzer zugeordnet sind.

    Args:
        token (str): JWT-Token.

    Returns:
        Optional[List[Dict[str, Any]]]: Liste der Götter oder None bei Fehler.
    """
    try:
        logger.info(f"Götter für Benutzer {token} abrufen")
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/gods",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Götter für Benutzer {token} gefunden")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Götter: {exc}")
        return None


def create_god(token: str, god_data: dict) -> Optional[Dict[str, Any]]:
    """
    Erstellt einen neuen Gott.

    Args:
        token (str): JWT-Token.
        god_data (dict): Daten des neuen Gottes.

    Returns:
        Optional[Dict[str, Any]]: Daten des erstellten Gottes oder None bei Fehler.
    """
    try:
        logger.info(f"Erstelle neuen Gott für Benutzer {token}")
        logger.info(f"Gott-Daten: {god_data}")
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/gods",
            god_data,
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.status_code == 201:
            logger.info(f"Neuer Gott für Benutzer {token} erfolgreich erstellt")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Erstellen eines Gottes: {exc}")
        return None


def update_god(token: str, god_id: UUID, god_data: dict) -> bool:
    """
    Aktualisiert einen existierenden Gott.

    Args:
        token (str): JWT-Token.
        god_id (UUID): ID des Gottes.
        god_data (dict): Neue Daten des Gottes.

    Returns:
        bool: True bei Erfolg, sonst False.
    """
    try:
        logger.info(f"Aktualisiere Gott {god_id} für Benutzer {token}")
        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/gods/{god_id}",
            headers={"Authorization": f"Bearer {token}"},
            data=json.dumps(god_data, cls=UUIDEncoder),
            timeout=30,
        )
        logger.info(f"Gott {god_id} für Benutzer {token} erfolgreich aktualisiert")
        return response.status_code == 200
    except Exception as exc:
        logger.exception(f"Fehler beim Aktualisieren des Gottes: {exc}")
        return False


def delete_god(token: str, god_id: UUID) -> bool:
    """
    Löscht einen Gott.

    Args:
        token (str): JWT-Token.
        god_id (UUID): ID des zu löschenden Gottes.

    Returns:
        bool: True bei Erfolg, sonst False.
    """
    try:
        logger.info(f"Lösche Gott {god_id} für Benutzer {token}")
        response = requests.delete(
            f"{cfg.API_BASE_URL}/api/v1/gods/{god_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        logger.info(f"Gott {god_id} für Benutzer {token} erfolgreich gelöscht")
        return response.status_code == 204
    except Exception as exc:
        logger.exception(f"Fehler beim Löschen des Gottes: {exc}")
        return False


def get_user_chats(token: str) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Chats des aktuellen Benutzers.

    Args:
        token (str): JWT-Token.

    Returns:
        Optional[List[Dict[str, Any]]]: Liste der Chats oder None bei Fehler.
    """
    try:
        logger.info(f"Chats für Benutzer abrufen: {token}")
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/chats",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Chats für Benutzer {token} gefunden")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Chats: {exc}")
        return None


def create_chat(token: str, god_id: UUID, title: str) -> Optional[Dict[str, Any]]:
    """
    Erstellt einen neuen Chat zwischen Benutzer und Gott.

    Args:
        token (str): JWT-Token.
        god_id (UUID): ID des Gottes.
        title (str): Titel des Chats.

    Returns:
        Optional[Dict[str, Any]]: Chat-Daten bei Erfolg, sonst None.
    """
    try:
        logger.info(f"Erstelle neuen Chat für Benutzer {token} mit Gott {god_id}")
        payload = {"god_id": god_id, "title": title}
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/chats",
            payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        if response.status_code == 201:
            logger.info(f"Neuer Chat für Benutzer {token} erfolgreich erstellt")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Erstellen des Chats: {exc}")
        return None


def delete_chat(token: str, chat_id: UUID) -> bool:
    """
    Löscht einen Chat samt aller Nachrichten.

    Args:
        token (str): JWT-Token.
        chat_id (UUID): ID des zu löschenden Chats.

    Returns:
        bool: True bei Erfolg, sonst False.
    """
    try:
        logger.info(f"Lösche Chat {chat_id} für Benutzer {token}")
        response = requests.delete(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        logger.info(f"Chat {chat_id} für Benutzer {token} erfolgreich gelöscht")
        return response.status_code == 204
    except Exception as exc:
        logger.exception(f"Fehler beim Löschen des Chats: {exc}")
        return False


def get_chat_messages(token: str, chat_id: UUID) -> Optional[List[Dict[str, Any]]]:
    """
    Holt alle Nachrichten eines Chats.

    Args:
        token (str): JWT-Token.
        chat_id (UUID): ID des Chats.

    Returns:
        Optional[List[Dict[str, Any]]]: Liste der Nachrichten oder None bei Fehler.
    """
    try:
        logger.info(f"Chat-Nachrichten für Chat {chat_id} abrufen")
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Nachrichten für Chat {chat_id} gefunden")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Chat-Nachrichten: {exc}")
        return None


def send_user_message(token: str, chat_id: UUID, message: str) -> bool:
    """Sendet eine Nachricht des Benutzers an einen Chat."""
    try:
        logger.info(f"Sende Nachricht an Chat {chat_id}")
        payload = {"content": message}
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}/messages",
            payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        return response.status_code == 201
    except Exception as exc:
        logger.exception(f"Fehler beim Senden der Nachricht: {exc}")
        return False


def generate_llm_response(token: str, chat_id: UUID, user_message: str) -> Optional[str]:
    """
    Generiert eine Antwort der KI für einen Chat (Streaming-Variante).

    Args:
        token (str): JWT-Token.
        chat_id (UUID): ID des Chats.
        user_message (str): Nachricht des Benutzers.

    Returns:
        Optional[str]: KI-Antwort oder None bei Fehler.
    """
    try:
        logger.info(f"Starte LLM-Streaming-Antwort für Chat {chat_id}")
        payload = {"content": user_message}
        with requests.post(
            f"{cfg.API_BASE_URL}/api/v1/llm/chats/{chat_id}/generate/stream",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            data=json.dumps(payload, cls=UUIDEncoder),
            timeout=60,
            stream=True
        ) as response:
            response.raise_for_status()
            full_response = ""
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    # Zeilenweise von Server empfangen, können direkt genutzt werden
                    full_response += line
            logger.info(f"LLM-Antwort für Chat {chat_id} erfolgreich generiert")
            return full_response
    except Exception as exc:
        logger.exception(f"Fehler beim Generieren der LLM-Antwort: {exc}")
        return None



def create_god_with_llm(token: str, god_data: dict) -> Optional[Dict[str, Any]]:
    """
    Erstellt einen neuen Gott unter Nutzung der LLM-basierten Generierung.

    Args:
        token (str): JWT-Token.
        god_data (dict): Daten des neuen Gottes.

    Returns:
        Optional[Dict[str, Any]]: Daten des erstellten Gottes oder None bei Fehler.
    """
    try:
        logger.info(f"Erstelle neuen LLM-Gott für Benutzer {token}")
        logger.info(f"LLM-Gott-Daten: {god_data}")
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/llm/gods/create",
            god_data,
            headers={"Authorization": f"Bearer {token}"},
        )
        logger.info(f"LLM-Gott-Daten Antwort: {response.text}")
        if response.status_code == 201:
            logger.info(f"Neuer LLM-Gott für Benutzer {token} erfolgreich erstellt")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Erstellen eines LLM-Gottes: {exc}")
        return None


def enhance_god_with_llm(token: str, god_id: UUID, enhancement_request: str) -> Optional[Dict[str, Any]]:
    """
    Verbessert einen bestehenden Gott durch LLM-Generierung.

    Args:
        token (str): JWT-Token.
        god_id (UUID): ID des Gottes.
        enhancement_request (str): Verbesserungsanfrage.

    Returns:
        Optional[Dict[str, Any]]: Aktualisierte Gott-Daten oder None bei Fehler.
    """
    try:
        payload = {
            "god_id": god_id,
            "enhancement_request": enhancement_request
        }

        logger.info(f"Enhance Gott {god_id} für Benutzer {token} mit LLM")
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/llm/gods/enhance",
            payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        logger.info(f"LLM-Enhance Antwort: {response.text}")

        if response.status_code == 200:
            logger.info(f"Gott {god_id} für Benutzer {token} erfolgreich verbessert")
            return response.json()
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim LLM-Enhancement des Gottes: {exc}")
        return None
