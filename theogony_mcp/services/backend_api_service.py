"""
Service-Klasse für Backend-API-Aufrufe.
Zentrale Kommunikation zwischen MCP-Server und dem Theogony-Backend.
"""
import httpx
from typing import Dict, List, Optional, Any
from loguru import logger

from theogony_mcp.config import API_BASE_URL, HTTP_TIMEOUT


class BackendApiService:
    """
    Service für die Kommunikation mit dem Theogony-Backend.
    Verwaltet HTTP-Aufrufe und Authentication-Token.
    """

    def __init__(self):
        self.base_url = API_BASE_URL
        self.timeout = HTTP_TIMEOUT

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        token: str,
        json_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Führt HTTP-Request zum Backend aus.

        Args:
            method: HTTP-Methode (GET, POST, PUT, DELETE)
            endpoint: API-Endpoint (z.B. "/gods")
            token: JWT-Token für Authentication
            json_data: Optional JSON-Payload für POST/PUT

        Returns:
            Dict[str, Any]: Response-Daten vom Backend

        Raises:
            Exception: Bei HTTP-Fehlern oder Backend-Problemen
        """
        url = f"{self.base_url}/api/v1/{endpoint}"
        headers = {"Authorization": f"Bearer {token}"}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                if method.upper() == "GET":
                    response = await client.get(url, headers=headers)
                elif method.upper() == "POST":
                    response = await client.post(url, headers=headers, json=json_data)
                elif method.upper() == "PUT":
                    response = await client.put(url, headers=headers, json=json_data)
                elif method.upper() == "DELETE":
                    response = await client.delete(url, headers=headers)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

                response.raise_for_status()

                if response.status_code == 204:
                    return {"success": True}

                return response.json()

            except httpx.HTTPStatusError as http_error:
                logger.error(f"HTTP-Fehler beim {method} {url}: {http_error.response.status_code}")
                raise Exception(f"Backend-Fehler: {http_error.response.status_code}")
            except httpx.RequestError as request_error:
                logger.error(f"Request-Fehler beim {method} {url}: {request_error}")
                raise Exception("Backend nicht erreichbar")
            except Exception as general_error:
                logger.error(f"Unerwarteter Fehler beim {method} {url}: {general_error}")
                raise Exception(f"Fehler bei Backend-Kommunikation: {general_error}")

    async def get_current_user(self, token: str) -> Dict[str, Any]:
        """Holt aktuelle Benutzerinformationen."""
        return await self._make_request("GET", "/users/me", token)

    async def get_user_gods(self, token: str) -> List[Dict[str, Any]]:
        """Holt alle Götter des authentifizierten Benutzers."""
        return await self._make_request("GET", "/gods", token)

    async def get_god_by_id(self, token: str, god_id: str) -> Dict[str, Any]:
        """Holt spezifischen Gott anhand ID."""
        return await self._make_request("GET", f"/gods/{god_id}", token)

    async def create_god(self, token: str, god_data: Dict[str, Any]) -> Dict[str, Any]:
        """Erstellt neuen Gott."""
        return await self._make_request("POST", "/gods", token, god_data)

    async def update_god(self, token: str, god_id: str, god_data: Dict[str, Any]) -> Dict[str, Any]:
        """Aktualisiert bestehenden Gott."""
        return await self._make_request("PUT", f"/gods/{god_id}", token, god_data)

    async def delete_god(self, token: str, god_id: str) -> Dict[str, Any]:
        """Löscht Gott."""
        return await self._make_request("DELETE", f"/gods/{god_id}", token)

    async def get_user_chats(self, token: str) -> List[Dict[str, Any]]:
        """Holt alle Chats des Benutzers."""
        return await self._make_request("GET", "/chats", token)

    async def get_chat_by_id(self, token: str, chat_id: str) -> Dict[str, Any]:
        """Holt spezifischen Chat mit Nachrichten."""
        return await self._make_request("GET", f"/chats/{chat_id}", token)

    async def create_chat(self, token: str, chat_data: Dict[str, Any]) -> Dict[str, Any]:
        """Erstellt neuen Chat."""
        return await self._make_request("POST", "/chats", token, chat_data)

    async def get_chat_messages(self, token: str, chat_id: str) -> List[Dict[str, Any]]:
        """Holt alle Nachrichten eines Chats."""
        return await self._make_request("GET", f"/chats/{chat_id}/messages", token)

    async def send_chat_message(self, token: str, chat_id: str, message_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sendet neue Nachricht in Chat.

        Erwartet message_data als Dict mit Schlüsseln wie 'message' und optional 'sender_type'.
        """
        return await self._make_request("POST", f"/chats/{chat_id}/messages", token, message_data)

    async def delete_chat(self, token: str, chat_id: str) -> Dict[str, Any]:
        """Löscht Chat."""
        return await self._make_request("DELETE", f"/chats/{chat_id}", token)

    async def get_chats_with_god(self, token: str, god_id: str) -> List[Dict[str, Any]]:
        """Holt alle Chats mit einem spezifischen Gott."""
        return await self._make_request("GET", f"/gods/{god_id}/chats", token)
