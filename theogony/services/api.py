"""
HTTP-API-Client für das Frontend.

Warum/Wofür: Bündelt alle REST-Aufrufe an das Backend für eine klare Trennung
vom UI-Code und einheitliches Logging/Fehlerhandling.
"""
from typing import Dict, Optional, Any, List
import requests
from loguru import logger

from theogony import config as cfg


def authenticate_user(username: str, password: str) -> Optional[str]:
    """Authentifiziert Benutzer und liefert ein JWT-Token zurück."""
    try:
        response = requests.post(
            f"{cfg.API_BASE_URL}/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30,
        )
        if response.status_code == 200:
            token_data = response.json()
            logger.info(f"Benutzer {username} erfolgreich authentifiziert")
            return token_data.get("access_token")
        logger.warning(f"Authentifizierung fehlgeschlagen: {response.status_code}")
        return None
    except Exception as exc:
        logger.exception(f"Fehler bei Authentifizierung: {exc}")
        return None


def register_user(username: str, password: str) -> bool:
    """Registriert einen neuen Benutzer."""
    try:
        response = requests.post(
            f"{cfg.API_BASE_URL}/auth/register",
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
    """Holt Benutzerinformationen für das aktuelle Token."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/users/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 200 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Laden des Nutzers: {exc}")
        return None


def delete_user_account(token: str) -> bool:
    """Löscht den aktuellen Benutzeraccount."""
    try:
        response = requests.delete(
            f"{cfg.API_BASE_URL}/users/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.status_code == 204
    except Exception as exc:
        logger.exception(f"Fehler beim Löschen des Accounts: {exc}")
        return False


def get_user_gods(token: str) -> Optional[List[Dict[str, Any]]]:
    """Holt alle Götter des Benutzers."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/gods",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 200 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Götter: {exc}")
        return None


def create_god(token: str, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Erstellt einen neuen Gott."""
    try:
        response = requests.post(
            f"{cfg.API_BASE_URL}/gods",
            json=god_data,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 201 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Erstellen des Gottes: {exc}")
        return None


def update_god(token: str, god_id: str, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Aktualisiert einen Gott."""
    try:
        response = requests.put(
            f"{cfg.API_BASE_URL}/gods/{god_id}",
            json=god_data,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 200 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Aktualisieren des Gottes: {exc}")
        return None


def delete_god(token: str, god_id: str) -> bool:
    """Löscht einen Gott."""
    try:
        response = requests.delete(
            f"{cfg.API_BASE_URL}/gods/{god_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.status_code == 204
    except Exception as exc:
        logger.exception(f"Fehler beim Löschen des Gottes: {exc}")
        return False


def get_user_chats(token: str) -> Optional[List[Dict[str, Any]]]:
    """Holt alle Chats des Benutzers."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/chats",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 200 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Chats: {exc}")
        return None


def create_chat(token: str, god_id: str, title: str) -> Optional[Dict[str, Any]]:
    """Erstellt einen neuen Chat."""
    try:
        payload = {"god_id": god_id, "title": title}
        response = requests.post(
            f"{cfg.API_BASE_URL}/chats",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 201 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Erstellen des Chats: {exc}")
        return None


def get_chat_messages(token: str, chat_id: str) -> Optional[List[Dict[str, Any]]]:
    """Holt Nachrichten eines Chats."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/chats/{chat_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 200 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Chat-Nachrichten: {exc}")
        return None


def send_user_message(token: str, chat_id: str, message: str) -> Optional[Dict[str, Any]]:
    """Sendet eine Benutzer-Nachricht in den Chat."""
    try:
        payload = {"content": message, "sender_type": "user"}
        response = requests.post(
            f"{cfg.API_BASE_URL}/chats/{chat_id}/messages",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.json() if response.status_code == 201 else None
    except Exception as exc:
        logger.exception(f"Fehler beim Senden der Nachricht: {exc}")
        return None
