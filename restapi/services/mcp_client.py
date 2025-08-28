import json
import aiohttp
from typing import Dict, Any, Optional
from loguru import logger
from uuid import uuid4
from restapi.settings import settings


class MCPClient:
    """
    Client für die Kommunikation mit dem FastMCP Server über SSE.

    - Nutzt automatisch user_token für Authentifizierung.
    - Verwaltet zusätzlich eine session_id, die bei jedem Request mitgeschickt wird.
    """

    def __init__(self, user_token: Optional[str] = None):
        self.mcp_base_url = settings.MCP_BASE_URL
        self.user_token: Optional[str] = user_token
        self.session: Optional[aiohttp.ClientSession] = None
        self.session_id: str = str(uuid4())
        logger.info(f"MCPClient initialisiert mit session_id={self.session_id}")

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def _ensure_session(self):
        """Sorgt dafür, dass eine aiohttp Session existiert."""
        if not self.session:
            self.session = aiohttp.ClientSession()

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Ruft ein MCP-Tool über JSON-RPC auf.
        Nutzt automatisch den user_token und die session_id der Instanz.
        """

        if not self.user_token:
            logger.error("Kein user_token gesetzt, Tool-Aufruf nicht möglich")
            return {"error": "user_token nicht gesetzt"}

        await self._ensure_session()
        request_id = str(uuid4())
        jsonrpc_request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments,
                "session_id": self.session_id  # Session-ID mitgeben
            }
        }

        headers = {
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.user_token}"  # Automatisch in Context beim Server verfügbar
        }

        try:
            async with self.session.post(self.mcp_base_url, json=jsonrpc_request, headers=headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"MCP-Server Fehler {response.status}: {error_text}")
                    raise Exception(f"MCP-Server Fehler: {response.status} - {error_text}")

                async for line in response.content:
                    line = line.decode("utf-8").strip()
                    if not line:
                        continue
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            response_data = json.loads(data)
                            if "error" in response_data:
                                raise Exception(
                                    f"MCP-Tool Fehler: {response_data['error'].get('message', 'Unbekannter Fehler')}"
                                )
                            if "result" in response_data:
                                return response_data["result"]
                        except json.JSONDecodeError as e:
                            logger.warning(f"Konnte JSON nicht parsen: {data} - {e}")
        except Exception as e:
            logger.error(f"Fehler bei MCP-Tool-Aufruf {tool_name}: {e}")
            raise

    async def get_available_tools(self) -> Optional[Dict[str, Any]]:
        """
        Holt verfügbare Tools vom MCP-Server.
        Nutzt automatisch user_token und session_id der Instanz.
        """
        if not self.user_token:
            logger.warning("Kein user_token gesetzt, Tools können nicht abgerufen werden")
            return {}

        await self._ensure_session()
        request_id = str(uuid4())
        jsonrpc_request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "resources/call",
            "params": {
                "name": "resource://theogony-info",
                "arguments": {},
                "session_id": self.session_id
            }
        }

        headers = {
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.user_token}"
        }

        try:
            async with self.session.post(self.mcp_base_url, json=jsonrpc_request, headers=headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"MCP-Server Fehler {response.status}: {error_text}")
                    return {}

                async for line in response.content:
                    line = line.decode("utf-8").strip()
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            resp_json = json.loads(data)
                            if "result" in resp_json:
                                return resp_json["result"]
                        except json.JSONDecodeError as e:
                            logger.warning(f"Fehler beim JSON-Parsing: {e}")
                            continue
        except Exception as e:
            logger.error(f"Fehler beim Abrufen der MCP-Resource: {e}")
            return {}

    async def health_check(self) -> bool:
        """Führt einen Health Check gegen den MCP-Server durch."""
        await self._ensure_session()
        try:
            health_url = f"{self.mcp_base_url}/health"
            async with self.session.get(health_url) as response:
                return response.status == 200
        except Exception as e:
            logger.error(f"MCP-Server Health Check fehlgeschlagen: {e}")
            return False

    async def close(self):
        """Schließt die HTTP Session falls offen."""
        if self.session and not self.session.closed:
            await self.session.close()
