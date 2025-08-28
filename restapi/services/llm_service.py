from openai import AsyncOpenAI
from typing import Optional, cast, Dict, Any, List
from loguru import logger
from restapi.settings import settings
from openai.types.chat import ChatCompletionToolParam
from restapi.services.mcp_client import MCPClient


class LlmService:
    """Service für LLM-Interaktionen (Chat Completions und MCP-Tooling) mit JWT-unterstützten MCP-Calls."""

    def __init__(self, user_token: Optional[str] = None):
        """Initialisiert den LLM-Client und optional den MCPClient mit user_token."""
        self.client = AsyncOpenAI(
            base_url=settings.LLM_URL,
            api_key=settings.LLM_API_KEY,
        )
        self.model = settings.LLM_MODEL
        self.tools: Optional[List[ChatCompletionToolParam]] = None
        self.mcp_client: Optional[MCPClient] = MCPClient(user_token=user_token) if user_token else None

    async def fetch_mcp_tools(self) -> List[ChatCompletionToolParam]:
        """Ruft Tool-Definitionen vom MCP-Server ab und konvertiert sie in OpenAI-Tool-Spezifikationen."""
        if not self.mcp_client:
            logger.warning("Kein MCPClient verfügbar, Tools können nicht geladen werden.")
            return []

        try:
            async with self.mcp_client:
                tool_info = await self.mcp_client.get_available_tools()

            if not tool_info or "available_tools" not in tool_info:
                logger.warning("Keine Tool-Informationen vom MCP-Server erhalten")
                return []

            tools = []
            for category, tool_names in tool_info["available_tools"].items():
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

            logger.info(f"Erfolgreich {len(tools)} MCP-Tools geladen")
            return cast(List[ChatCompletionToolParam], tools)
        except Exception as exception:
            logger.error(f"Fehler beim Laden der MCP-Tools: {exception}")
            return []

    async def call_mcp_tool(self, tool_name: str, args: dict) -> dict:
        """Ruft ein MCP-Tool per SSE auf und gibt dessen Antwort zurück."""
        if not self.mcp_client:
            logger.error("Kein MCPClient verfügbar, Tool-Aufruf nicht möglich")
            return {"error": "MCPClient nicht initialisiert"}

        try:
            logger.debug(f"Rufe MCP-Tool '{tool_name}' mit Args {args} auf")
            async with self.mcp_client:
                result = await self.mcp_client.call_tool(tool_name, args)
            return result
        except Exception as exception:
            logger.error(f"Fehler beim MCP-Tool-Aufruf {tool_name}: {exception}")
            return {"error": str(exception)}

    async def generate_chat_completion(self, messages, max_tokens: int = 15000) -> Optional[str]:
        """Erzeugt eine Chat-Antwort des LLMs mit optionaler Ausführung von MCP-Tools."""
        try:
            if self.tools is None and self.mcp_client:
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

            if message.tool_calls and self.mcp_client:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    import json
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}

                    result = await self.call_mcp_tool(tool_name, args)

                    followup = await self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            *messages,
                            message,
                            {"role": "function", "tool_call_id": tool_call.id, "content": str(result)},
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

    async def create_god_with_llm(self, basic_concept: str, mythology: str, domain: str) -> Optional[Dict[str, Any]]:
        """Erstellt einen neuen Gott mit LLM-Unterstützung, persistiert über MCP-Tool."""
        try:
            if self.tools is None and self.mcp_client:
                self.tools = await self.fetch_mcp_tools()

            system_prompt = f"""Du bist ein Experte für Mythologie und Götter-Erschaffung.
AUFGABE: Erstelle einen detaillierten, authentischen Gott für die {mythology} Mythologie.
Antworte NICHT direkt mit JSON, sondern nutze ausschließlich das MCP-Tool `create_god_with_context`.
"""
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user",
                 "content": f"Erstelle einen Gott für {mythology} mit Konzept: {basic_concept}. Zuständigkeitsbereich: {domain}"}
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=16000,
                temperature=0.8,
                tools=self.tools,
                tool_choice="auto",
            )

            message = response.choices[0].message

            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    import json
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}

                    result = await self.call_mcp_tool(tool_name, args)
                    if isinstance(result, dict) and result.get("success") and "god" in result:
                        return result
            return None
        except Exception as exception:
            logger.error(f"Fehler bei Gott-Erstellung: {exception}")
            return None

    async def enhance_god_with_llm(self, god_data: Dict[str, Any], enhancement_request: str) -> Optional[
        Dict[str, Any]]:
        """Verbessert einen bestehenden Gott über LLM und MCP."""
        try:
            if self.tools is None and self.mcp_client:
                self.tools = await self.fetch_mcp_tools()

            system_prompt = f"""Du bist ein Experte für Mythologie und Götter-Entwicklung.
AUFGABE: Verbessere einen bestehenden Gott basierend auf der Anfrage.
BESTEHENDER GOTT: {god_data}
Rufe IMMER das Tool `update_god_with_context` auf
"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Verbesserungsanfrage: {enhancement_request}"}
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=16000,
                temperature=0.7,
                tools=self.tools,
                tool_choice="auto",
            )

            message = response.choices[0].message
            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    import json
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}
                    if "god_id" not in args:
                        args["god_id"] = str(god_data["id"])

                    result = await self.call_mcp_tool(tool_name, args)
                    if isinstance(result, dict) and result.get("success") and "god" in result:
                        return result
            return None
        except Exception as exc:
            logger.error(f"Fehler bei Gott-Verbesserung: {exc}")
            return None
