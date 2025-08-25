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
        data=json.dumps(payload, cls=UUIDEncoder),
        headers={**headers, "Content-Type": "application/json"},
        timeout=timeout
    )


def authenticate_user(username: str, password: str) -> Optional[str]:
    """Authentifiziert Benutzer und liefert ein JWT-Token zurück."""
    try:
        response = requests.post(
            f"{cfg.API_BASE_URL}/api/v1/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=30,
        )
        if response.status_code == 200:
            token_data = response.json()
            logger.info(f"Benutzer {username} erfolgreich authentifiziert")
            if "data" in token_data:
                return token_data["data"].get("access_token")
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
    """Holt Benutzerinformationen für das aktuelle Token."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Laden des Nutzers: {exc}")
        return None


def delete_user_account(token: str) -> bool:
    """Löscht den aktuellen Benutzeraccount."""
    try:
        response = requests.delete(
            f"{cfg.API_BASE_URL}/api/v1/users/me",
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
            f"{cfg.API_BASE_URL}/api/v1/gods",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Götter: {exc}")
        return None


def delete_god(token: str, god_id: UUID) -> bool:
    """Löscht einen Gott."""
    try:
        response = requests.delete(
            f"{cfg.API_BASE_URL}/api/v1/gods/{god_id}",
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
            f"{cfg.API_BASE_URL}/api/v1/chats",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Chats: {exc}")
        return None


def create_chat(token: str, god_id: UUID, title: str) -> Optional[Dict[str, Any]]:
    """Erstellt einen neuen Chat."""
    try:
        payload = {"god_id": god_id, "title": title}
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/chats",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=30
        )
        if response.status_code == 201:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Erstellen des Chats: {exc}")
        return None


def delete_chat(token: str, chat_id: UUID) -> bool:
    """Löscht einen Chat."""
    try:
        response = requests.delete(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        return response.status_code == 204
    except Exception as exc:
        logger.exception(f"Fehler beim Löschen des Chats: {exc}")
        return False


def get_chat_messages(token: str, chat_id: UUID) -> Optional[List[Dict[str, Any]]]:
    """Holt Nachrichten eines Chats."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}/messages",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Chat-Nachrichten: {exc}")
        return None


def send_user_message(token: str, chat_id: UUID, message: str) -> Optional[Dict[str, Any]]:
    """Sendet eine Benutzer-Nachricht in den Chat."""
    try:
        payload = {"content": message, "sender_type": "user"}
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}/messages",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=30
        )
        if response.status_code == 201:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Senden der Nachricht: {exc}")
        return None


def get_chats_with_god(token: str, god_id: UUID) -> Optional[List[Dict[str, Any]]]:
    """Holt alle Chats mit einem spezifischen Gott."""
    try:
        response = requests.get(
            f"{cfg.API_BASE_URL}/api/v1/gods/{god_id}/chats",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            data = response.json()
            return data.get("data") if "data" in data else data
        return None
    except Exception as exc:
        logger.exception(f"Fehler beim Abrufen der Gott-Chats: {exc}")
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
            "user_id": user_id,
            "chat_id": chat_id,
            "user_message": user_message
        }
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/llm/chat/generate",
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


def create_god_with_llm(token: str, basic_concept: str, mythology: str, domain: str) -> Dict[str, Any]:
    """
    Erstellt einen neuen Gott mit LLM-Unterstützung.

    Args:
        token: JWT-Token für Authentifizierung
        basic_concept: Grundkonzept/Idee für den Gott
        mythology: Gewählte Mythologie
        domain: Zuständigkeitsbereich

    Returns:
        Dict mit 'success' (bool) und entweder 'god_data' oder 'error'
    """
    try:
        payload = {
            "basic_concept": basic_concept,
            "mythology": mythology,
            "domain": domain
        }
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/llm/gods/create",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=120
        )

        if response.status_code == 200:
            data = response.json()
            logger.info("LLM-Gott erfolgreich erstellt")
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


def enhance_god_with_llm(token: str, god_id: UUID, enhancement_request: str) -> Dict[str, Any]:
    """
    Verbessert einen bestehenden Gott mit LLM-Unterstützung.

    Args:
        token: JWT-Token für Authentifizierung
        god_id: UUID des zu verbessernden Gottes
        enhancement_request: Beschreibung der gewünschten Verbesserung

    Returns:
        Dict mit 'success' (bool) und entweder 'enhanced_god_data' oder 'error'
    """
    try:
        payload = {
            "god_id": god_id,
            "enhancement_request": enhancement_request
        }
        response = _post_json(
            f"{cfg.API_BASE_URL}/api/v1/llm/gods/enhance",
            payload,
            {"Authorization": f"Bearer {token}"},
            timeout=120
        )

        if response.status_code == 200:
            data = response.json()
            logger.info("LLM-Gott-Verbesserung erfolgreich")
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


def update_god(token: str, god_id: UUID, name: str, domain: str, description: str = None,
               personality: str = None, powers: str = None, appearance: str = None) -> bool:
    """Aktualisiert einen bestehenden Gott."""
    try:
        payload = {
            "name": name,
            "domain": domain
        }
        if description:
            payload["description"] = description
        if personality:
            payload["personality"] = personality
        if powers:
            payload["powers"] = powers
        if appearance:
            payload["appearance"] = appearance

        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/gods/{god_id}",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Gott {god_id} erfolgreich aktualisiert")
            return True
        logger.warning(f"Gott-Update fehlgeschlagen: {response.status_code}")
        return False
    except Exception as exc:
        logger.exception(f"Fehler beim Aktualisieren des Gottes: {exc}")
        return False


def update_chat_title(token: str, chat_id: UUID, new_title: str) -> bool:
    """Aktualisiert den Titel eines Chats."""
    try:
        payload = {"title": new_title}
        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/chats/{chat_id}",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Chat {chat_id} erfolgreich umbenannt")
            return True
        logger.warning(f"Chat-Umbenennung fehlgeschlagen: {response.status_code}")
        return False
    except Exception as exc:
        logger.exception(f"Fehler beim Umbenennen des Chats: {exc}")
        return False


def change_password(token: str, current_password: str, new_password: str) -> bool:
    """Ändert das Passwort des aktuellen Benutzers."""
    try:
        payload = {
            "current_password": current_password,
            "new_password": new_password
        }
        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/users/me/password",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info("Passwort erfolgreich geändert")
            return True
        logger.warning(f"Passwort-Änderung fehlgeschlagen: {response.status_code}")
        return False
    except Exception as exc:
        logger.exception(f"Fehler beim Ändern des Passworts: {exc}")
        return False


def update_user_profile(token: str, username: str = None, email: str = None) -> bool:
    """Aktualisiert das Benutzerprofil."""
    try:
        payload = {}
        if username:
            payload["username"] = username
        if email:
            payload["email"] = email

        if not payload:
            return True  # Nichts zu ändern

        response = requests.put(
            f"{cfg.API_BASE_URL}/api/v1/users/me",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info("Profil erfolgreich aktualisiert")
            return True
        logger.warning(f"Profil-Update fehlgeschlagen: {response.status_code}")
        return False
    except Exception as exc:
        logger.exception(f"Fehler beim Aktualisieren des Profils: {exc}")
        return False

