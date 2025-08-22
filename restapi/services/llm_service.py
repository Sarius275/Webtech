from openai import AsyncOpenAI
from typing import Optional, cast
from loguru import logger
from restapi.settings import settings
import aiohttp
from openai.types.chat import ChatCompletionToolParam


class LlmService:
    """Service für LLM-Interaktionen (Chat Completions und MCP-Tooling).

    Worum/Wofür:
    - Kapselt die Kommunikation mit dem LLM-Provider
    - Bindet externe MCP-Tools als "Function Calling"-Tools ein
    - Stellt eine konsistente API für Chat-Antworten bereit
    """
    def __init__(self):
        """Initialisiert den LLM-Client und die Modell-/Tool-Konfiguration.

        Worum/Wofür: Zentralisierte Konfiguration, um spätere Aufrufe konsistent zu halten.

        :return: None
        """
        self.client = AsyncOpenAI(
            base_url=settings.LLM_URL,
            api_key=settings.LLM_API_KEY,
        )
        self.model = settings.LLM_MODEL
        self.tools: Optional[list[ChatCompletionToolParam]] = None

    async def fetch_mcp_tools(self) -> list[ChatCompletionToolParam]:
        """
        Ruft Tool-Definitionen vom MCP-Server ab und konvertiert sie in OpenAI-Tool-Spezifikationen.

        Worum/Wofür: Ermöglicht dem LLM, externe Fähigkeiten (Recherche, Backend-Aktionen) strukturiert aufzurufen.

        :return: Liste von Tool-Definitionen im OpenAI-Format
        :raises aiohttp.ClientResponseError: Bei HTTP-Statusfehlern des MCP-Servers
        :raises aiohttp.ClientError: Bei Netzwerk-/Transportfehlern
        :raises Exception: Bei unerwarteten Fehlern/Antwortformaten
        """
        async with aiohttp.ClientSession() as session:
            async with session.get(settings.MCP_BASE_URL + "/resources/resource://theogony-info") as response:
                response.raise_for_status()
                info = await response.json()

        tools = []
        for category, tool_names in info["available_tools"].items():
            for tool_name in tool_names:
                tools.append({
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": f"Call MCP tool `{tool_name}` from category `{category}`.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "args": {
                                    "type": "object",
                                    "description": "Arguments for the MCP tool, as key-value pairs."
                                }
                            },
                            "required": ["args"],
                        },
                    }
                })
        return cast(list[ChatCompletionToolParam], tools)

    async def call_mcp_tool(self, tool_name: str, args: dict) -> dict:
        """
        Ruft ein MCP-Tool per HTTP auf und gibt dessen Antwort zurück.

        Worum/Wofür: Führt Tool-Aufrufe außerhalb des LLMs aus (Server-Seite) und liefert das Ergebnis.

        :param tool_name: Name des aufzurufenden MCP-Tools
        :param args: Argumente als Key-Value-Paare für den Tool-Aufruf
        :return: Antwort des MCP-Servers als Dict; bei Fehlern ein Dict mit Schlüssel "error"
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    settings.MCP_BASE_URL + "/tools/" + tool_name,
                    json=args,
                    timeout=30,
                ) as response:
                    response.raise_for_status()
                    data = await response.json()
                    return data
        except Exception as exception:
            logger.error(f"Error calling MCP tool {tool_name}: {exception}")
            return {"error": str(exception)}

    async def generate_chat_completion(self, messages, max_tokens: int = 15000) -> Optional[str]:
        """
        Erzeugt eine Chat-Antwort des LLMs mit optionaler Ausführung von MCP-Tools.

        Worum/Wofür: Nutzt Nachrichtenverlauf und Tool-Aufrufe, um eine möglichst hilfreiche Antwort zu produzieren.

        :param messages: Liste von Nachrichten-Dicts mit mindestens "role" und "content"; kann Tool-Nachrichten enthalten
        :param max_tokens: Maximale Anzahl an Antwort-Tokens
        :return: Antworttext des LLM als String; None bei Fehler oder leerer Antwort
        :raises Exception: Weitergereichte Ausnahmen des Clients werden intern geloggt und als None signalisiert
        """
        try:
            if self.tools is None:
                self.tools = await self.fetch_mcp_tools()

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7,
                tools=self.tools,
                tool_choice="auto",
            )

            message = response.choices[0].message

            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    args = tool_call.function.arguments or {}
                    logger.debug(f"Tool call detected: {tool_name}({args})")

                    result = await self.call_mcp_tool(tool_name, args)

                    followup = await self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            *messages,
                            message,
                            {
                                "role": "function",
                                "tool_call_id": tool_call.id,
                                "content": str(result),
                            },
                        ],
                        max_tokens=max_tokens,
                    )
                    return followup.choices[0].message.content.strip()

            if message.content:
                return message.content.strip()
            return None

        except Exception as exception:
            logger.error(f"Fehler bei LLM-Anfrage: {exception}")
            return None
