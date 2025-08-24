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
    """Custom JSON Encoder der UUIDs automatisch zu Strings konvertiert."""
    def default(self, obj):
        if isinstance(obj, UUID):
            return str(obj)
        return super().default(obj)


def _post_json(url: str, payload: dict, headers: dict, timeout: int = 30) -> requests.Response:
    """Helper-Funktion für POST-Requests mit automatischer UUID-Serialisierung."""
    return requests.post(
        url,
        data=json.dumps(payload, cls=UUIDEncoder),  # Automatische UUID-Konvertierung
        headers={**headers, "Content-Type": "application/json"},
        timeout=timeout
    )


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


def update_god(token: str, god_id: UUID, god_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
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


def delete_god(token: str, god_id: UUID) -> bool:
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


def create_chat(token: str, god_id: UUID, title: str) -> Optional[Dict[str, Any]]:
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


def get_chat_messages(token: str, chat_id: UUID) -> Optional[List[Dict[str, Any]]]:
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


def send_user_message(token: str, chat_id: UUID, message: str) -> Optional[Dict[str, Any]]:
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


def generate_llm_response(token: str, user_id: UUID, chat_id: UUID, user_message: str) -> Dict[str, Any]:
    """
    Generiert eine LLM-Antwort über den Backend-Endpunkt.

    Args:
        token: JWT-Token für Authentifizierung
        user_id: UUID des Benutzers
        chat_id: UUID des Chats
        user_message: Nachricht des Benutzers

    Returns:
        Dict mit 'success' (bool) und entweder 'reply' oder 'error'
    """
    try:
        payload = {
            "user_id": user_id,     # UUID bleibt UUID - wird automatisch serialisiert
            "chat_id": chat_id,     # UUID bleibt UUID - wird automatisch serialisiert
            "user_message": user_message
        }
        response = _post_json(
            f"{cfg.API_BASE_URL}/llm/chat/generate",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            logger.info("LLM-Chat-Antwort erfolgreich generiert")
            return {"success": True, "reply": data.get("reply", "")}
        else:
            error_msg = f"HTTP {response.status_code}"
            try:
                error_detail = response.json().get("detail", error_msg)
            except:
                error_detail = error_msg
            logger.warning(f"LLM-Chat-Anfrage fehlgeschlagen: {error_detail}")
            return {"success": False, "error": error_detail}

    except Exception as exc:
        logger.exception(f"Fehler bei LLM-Chat-Anfrage: {exc}")
        return {"success": False, "error": str(exc)}


def create_god_with_llm(token: str, user_id: UUID, basic_concept: str, mythology: str, domain: str) -> Dict[str, Any]:
    """
    Erstellt einen neuen Gott mit LLM-Unterstützung.

    Args:
        token: JWT-Token für Authentifizierung
        user_id: UUID des Benutzers
        basic_concept: Grundkonzept/Idee für den Gott
        mythology: Gewählte Mythologie
        domain: Zuständigkeitsbereich

    Returns:
        Dict mit 'success' (bool) und entweder 'god_data' oder 'error'
    """
    try:
        payload = {
            "user_id": user_id,  # UUID bleibt UUID - wird automatisch serialisiert
            "basic_concept": basic_concept,
            "mythology": mythology,
            "domain": domain
        }
        response = _post_json(
            f"{cfg.API_BASE_URL}/llm/gods/create",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=90
        )

        if response.status_code == 200:
            data = response.json()
            logger.info("Gott erfolgreich mit LLM erstellt")
            return {"success": True, "god_data": data.get("god_data", {})}
        else:
            error_msg = f"HTTP {response.status_code}"
            try:
                error_detail = response.json().get("detail", error_msg)
            except:
                error_detail = error_msg
            logger.warning(f"LLM-Gott-Erstellung fehlgeschlagen: {error_detail}")
            return {"success": False, "error": error_detail}

    except Exception as exc:
        logger.exception(f"Fehler bei LLM-Gott-Erstellung: {exc}")
        return {"success": False, "error": str(exc)}


def enhance_god_with_llm(token: str, user_id: UUID, god_id: UUID, enhancement_request: str) -> Dict[str, Any]:
    """
    Verbessert einen bestehenden Gott mit LLM-Unterstützung.

    Args:
        token: JWT-Token für Authentifizierung
        user_id: UUID des Benutzers
        god_id: UUID des zu verbessernden Gottes
        enhancement_request: Spezifische Verbesserungsanfrage

    Returns:
        Dict mit 'success' (bool) und entweder 'enhanced_god_data' oder 'error'
    """
    try:
        payload = {
            "user_id": user_id,    # UUID bleibt UUID - wird automatisch serialisiert
            "god_id": god_id,      # UUID bleibt UUID - wird automatisch serialisiert
            "enhancement_request": enhancement_request
        }
        response = _post_json(
            f"{cfg.API_BASE_URL}/llm/gods/enhance",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=75
        )

        if response.status_code == 200:
            data = response.json()
            logger.info("Gott erfolgreich mit LLM verbessert")
            return {"success": True, "enhanced_god_data": data.get("enhanced_god_data", {})}
        else:
            error_msg = f"HTTP {response.status_code}"
            try:
                error_detail = response.json().get("detail", error_msg)
            except:
                error_detail = error_msg
            logger.warning(f"LLM-Gott-Verbesserung fehlgeschlagen: {error_detail}")
            return {"success": False, "error": error_detail}

    except Exception as exc:
        logger.exception(f"Fehler bei LLM-Gott-Verbesserung: {exc}")
        return {"success": False, "error": str(exc)}
