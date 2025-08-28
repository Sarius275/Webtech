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
        logger.info(f"BackendApiService initialisiert mit Base-URL: {self.base_url}")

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

        logger.info(f"HTTP-Request vorbereiten: {method} {url} mit Payload: {json_data}")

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
                logger.info(f"HTTP-Request erfolgreich: {method} {url} -> Status {response.status_code}")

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
                logger.exception(f"Unerwarteter Fehler beim {method} {url}: {general_error}")
                raise Exception(f"Fehler bei Backend-Kommunikation: {general_error}")

    async def get_current_user(self, token: str) -> Dict[str, Any]:
        """Holt aktuelle Benutzerinformationen."""
        logger.info("Rufe aktuelle Benutzerinformationen ab.")
        return await self._make_request("GET", "/users/me", token)

    async def get_god_by_id(self, token: str, god_id: str) -> Dict[str, Any]:
        """Holt spezifischen Gott anhand ID."""
        logger.info(f"Rufe Gott mit ID {god_id} ab.")
        return await self._make_request("GET", f"/gods/{god_id}", token)

    async def create_god(self, token: str, god_data: Dict[str, Any]) -> Dict[str, Any]:
        """Erstellt neuen Gott."""
        logger.info(f"Erstelle neuen Gott mit Daten: {god_data}")
        return await self._make_request("POST", "/gods", token, god_data)

    async def update_god(self, token: str, god_id: str, god_data: Dict[str, Any]) -> Dict[str, Any]:
        """Aktualisiert bestehenden Gott."""
        logger.info(f"Aktualisiere Gott {god_id} mit Daten: {god_data}")
        return await self._make_request("PUT", f"/gods/{god_id}", token, god_data)

    async def create_chat(self, token: str, chat_data: Dict[str, Any]) -> Dict[str, Any]:
        """Erstellt neuen Chat."""
        logger.info(f"Erstelle neuen Chat mit Daten: {chat_data}")
        return await self._make_request("POST", "/chats", token, chat_data)

    async def get_chat_messages(self, token: str, chat_id: str) -> List[Dict[str, Any]]:
        """Holt alle Nachrichten eines Chats."""
        logger.info(f"Rufe Nachrichten für Chat {chat_id} ab.")
        return await self._make_request("GET", f"/chats/{chat_id}/messages", token)
