"""
MCP Client für die REST API zur Kommunikation mit dem FastMCP Server über SSE.
"""
import json
import aiohttp
from typing import Dict, Any, Optional
from loguru import logger
from uuid import uuid4
from restapi.settings import settings


class MCPClient:
    """Client für die Kommunikation mit dem FastMCP Server über Server-Sent Events."""

    def __init__(self):
        self.mcp_base_url = settings.MCP_BASE_URL
        self.session: Optional[aiohttp.ClientSession] = None

    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()

    async def _ensure_session(self):
        """Stellt sicher, dass eine Session vorhanden ist."""
        if not self.session:
            self.session = aiohttp.ClientSession()

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ruft ein MCP-Tool über JSON-RPC auf.

        Args:
            tool_name: Name des MCP-Tools
            arguments: Argumente für das Tool

        Returns:
            Antwort des MCP-Tools

        Raises:
            Exception: Bei Kommunikationsfehlern oder MCP-Fehlern
        """
        await self._ensure_session()

        # JSON-RPC Request erstellen
        request_id = str(uuid4())
        jsonrpc_request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }

        try:
            logger.info(f"Rufe MCP-Tool auf: {tool_name} mit Argumenten: {arguments}")

            # SSE-Verbindung zum MCP-Server aufbauen
            async with self.session.post(
                self.mcp_base_url,
                json=jsonrpc_request,
                headers={
                    "Accept": "text/event-stream, application/json",
                    "Content-Type": "application/json"
                }
            ) as response:

                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"MCP-Server Fehler {response.status}: {error_text}")
                    raise Exception(f"MCP-Server Fehler: {response.status} - {error_text}")

                # SSE-Stream lesen
                async for line in response.content:
                    line = line.decode('utf-8').strip()

                    if not line:
                        continue

                    if line.startswith('data: '):
                        data = line[6:]  # "data: " entfernen

                        if data == '[DONE]':
                            logger.debug("SSE-Stream beendet mit [DONE]")
                            break

                        try:
                            response_data = json.loads(data)

                            # JSON-RPC Response verarbeiten
                            if 'error' in response_data:
                                error = response_data['error']
                                logger.error(f"MCP-Tool Fehler: {error}")
                                raise Exception(f"MCP-Tool Fehler: {error.get('message', 'Unbekannter Fehler')}")

                            if 'result' in response_data:
                                logger.info(f"MCP-Tool {tool_name} erfolgreich ausgeführt")
                                return response_data['result']

                        except json.JSONDecodeError as json_error:
                            logger.warning(f"Konnte JSON nicht parsen: {data} - {json_error}")
                            continue

                    elif line.startswith('event: '):
                        event_type = line[7:]
                        logger.debug(f"SSE Event empfangen: {event_type}")
                        continue

                raise Exception("Keine gültige Antwort vom MCP-Server erhalten")

        except aiohttp.ClientError as network_error:
            logger.error(f"Netzwerkfehler bei MCP-Aufruf: {network_error}")
            raise Exception(f"Netzwerkfehler: {str(network_error)}")
        except Exception as general_error:
            logger.error(f"Fehler bei MCP-Tool-Aufruf {tool_name}: {general_error}")
            raise

    async def get_available_tools(self) -> Dict[str, Any]:
        """
        Holt die Liste der verfügbaren MCP-Tools über die Resource 'theogony-info'.

        Returns:
            Dictionary mit verfügbaren Tools und deren Beschreibungen
        """
        await self._ensure_session()

        # JSON-RPC Request für die Resource 'theogony-info'
        request_id = str(uuid4())
        jsonrpc_request = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "resources/call",
            "params": {
                "name": "resource://theogony-info",
                "arguments": {}
            }
        }

        try:
            logger.info("Rufe MCP-Resource 'theogony-info' ab")

            async with self.session.post(
                    self.mcp_base_url,
                    json=jsonrpc_request,
                    headers={
                        "Accept": "text/event-stream, apllication/json",
                        "Content-Type": "application/json"
                    }
            ) as response:

                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"MCP-Server Fehler {response.status}: {error_text}")
                    return {}

                async for line in response.content:
                    line = line.decode('utf-8').strip()
                    if not line:
                        continue
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            response_data = json.loads(data)
                            if "error" in response_data:
                                logger.error(f"MCP-Resource Fehler: {response_data['error']}")
                                return {}
                            if "result" in response_data:
                                logger.info("MCP-Resource 'theogony-info' erfolgreich abgerufen")
                                return response_data["result"]
                        except json.JSONDecodeError as json_error:
                            logger.warning(f"Konnte JSON nicht parsen: {data} - {json_error}")
                            continue
        except Exception as error:
            logger.error(f"Fehler beim Abrufen der MCP-Resource: {error}")
            return {}

    async def health_check(self) -> bool:
        """
        Prüft, ob der MCP-Server erreichbar ist.

        Returns:
            True wenn der Server erreichbar ist, False sonst
        """
        await self._ensure_session()

        try:
            # Health-Endpunkt ohne zusätzlichen Pfad
            health_url = f"{self.mcp_base_url}/health"
            async with self.session.get(health_url) as response:
                is_healthy = response.status == 200
                if is_healthy:
                    logger.info("MCP-Server Health Check erfolgreich")
                else:
                    logger.warning(f"MCP-Server Health Check fehlgeschlagen: {response.status}")
                return is_healthy
        except Exception as error:
            logger.error(f"MCP-Server Health Check fehlgeschlagen: {error}")
            return False

    async def close(self):
        """Schließt die HTTP-Session explizit."""
        if self.session and not self.session.closed:
            await self.session.close()
            logger.debug("MCP-Client Session geschlossen")


# Globale MCP-Client Instanz
mcp_client = MCPClient()
