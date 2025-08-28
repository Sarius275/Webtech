from openai import AsyncOpenAI
from typing import Optional, cast, Dict, Any, List
from loguru import logger
from restapi.settings import settings
from openai.types.chat import ChatCompletionToolParam
from restapi.services.mcp_client import mcp_client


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
        :raises Exception: Bei Kommunikationsfehlern oder unerwarteten Antwortformaten
        """
        try:
            # MCP Client verwenden um verfügbare Tools zu holen
            async with mcp_client:
                tool_info = await mcp_client.get_available_tools()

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
            return cast(list[ChatCompletionToolParam], tools)

        except Exception as exception:
            logger.error(f"Fehler beim Laden der MCP-Tools: {exception}")
            return []

    async def call_mcp_tool(self, tool_name: str, args: dict) -> dict:
        """
        Ruft ein MCP-Tool per SSE auf und gibt dessen Antwort zurück.

        Worum/Wofür: Führt Tool-Aufrufe außerhalb des LLMs aus (Server-Seite) und liefert das Ergebnis.

        :param tool_name: Name des aufzurufenden MCP-Tools
        :param args: Argumente als Key-Value-Paare für den Tool-Aufruf
        :return: Antwort des MCP-Servers als Dict; bei Fehlern ein Dict mit Schlüssel "error"
        """
        try:
            async with mcp_client:
                result = await mcp_client.call_tool(tool_name, args)
                return result

        except Exception as exception:
            logger.error(f"Fehler beim MCP-Tool-Aufruf {tool_name}: {exception}")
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

    async def create_god_with_llm(self,
                                  user_token: str,
                                  basic_concept: str,
                                  mythology: str,
                                  domain: str) -> Optional[Dict[str, Any]]:
        """
        Erstellt einen neuen Gott mit LLM-Unterstützung.
        Das LLM ruft dabei das MCP-Tool `create_god_with_context` auf,
        welches den Gott bereits im Backend persistiert.
        """
        try:
            if self.tools is None:
                self.tools = await self.fetch_mcp_tools()

            system_prompt = f"""Du bist ein Experte für Mythologie und Götter-Erschaffung.

            AUFGABE: Erstelle einen detaillierten, authentischen Gott für die {mythology} Mythologie.

            RICHTLINIEN:
            1. Nutze Wikipedia/DBpedia-Recherche (über MCP-Tools) für authentische mythologische Details
            2. Der Gott soll zum Zuständigkeitsbereich "{domain}" passen
            3. Erstelle eine konsistente, glaubwürdige Persönlichkeit
            4. Integriere kulturell passende Elemente der {mythology} Mythologie
            5. Erfinde einen Namen, der zur Mythologie passt

            WICHTIG: Rufe das MCP-Tool `create_god_with_context` auf, um den Gott zu persistieren.
            Antworte NICHT direkt mit JSON, sondern nutze ausschließlich das Tool.
            """

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user",
                 "content": f"Erstelle einen Gott für die {mythology} Mythologie mit dem Konzept: {basic_concept}. "
                            f"Zuständigkeitsbereich: {domain}"}
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=8000,
                temperature=0.8,
                tools=self.tools,
                tool_choice="auto",
            )

            message = response.choices[0].message

            # Tool-Aufruf verarbeiten
            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    import json
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}

                    if "user_token" not in args:
                        args["user_token"] = user_token

                    # MCP-Tool aufrufen → Gott wird persistiert
                    result = await self.call_mcp_tool(tool_name, args)

                    # Erwartetes Format: {"success": True, "god": {...}, ...}
                    if isinstance(result, dict) and result.get("success") and "god" in result:
                        return result  # direkt das persistierte God-Objekt zurückgeben

                    return None

            return None

        except Exception as exception:
            logger.error(f"Fehler bei Gott-Erstellung: {exception}")
            return None

    async def enhance_god_with_llm(self,
                                   user_token: str,
                                   god_data: Dict[str, Any],
                                   enhancement_request: str) -> Optional[Dict[str, Any]]:
        """
        Verbessert einen bestehenden Gott mit LLM-Unterstützung.
        Das LLM ruft dabei `update_god_with_context` auf, welches direkt persistiert.
        """
        try:
            if self.tools is None:
                self.tools = await self.fetch_mcp_tools()

            system_prompt = f"""Du bist ein Experte für Mythologie und Götter-Entwicklung.

            AUFGABE: Verbessere einen bestehenden Gott basierend auf der Anfrage.

            BESTEHENDER GOTT:
            {god_data}

            RICHTLINIEN:
            1. Behalte die Kern-Identität des Gottes bei
            2. Verbessere nur die angeforderten Aspekte
            3. Stelle mythologische Konsistenz sicher
            4. Nutze wenn sinnvoll Wikipedia-Recherche
            5. Rufe IMMER das Tool `update_god_with_context` auf
            """

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Verbesserungsanfrage: {enhancement_request}"}
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=6000,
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

                    if "user_token" not in args:
                        args["user_token"] = user_token
                    if "god_id" not in args:
                        args["god_id"] = str(god_data["id"])

                    # MCP-Update aufrufen → Gott wird persistiert
                    result = await self.call_mcp_tool(tool_name, args)

                    if isinstance(result, dict) and result.get("success") and "god" in result:
                        return result  # direkt persistierten Gott zurückgeben

            return None

        except Exception as exc:
            logger.error(f"Fehler bei Gott-Verbesserung: {exc}")
            return None

    async def generate_god_chat_response(self,
                                         god_data: Dict[str, Any],
                                         chat_messages: List[Dict[str, Any]],
                                         user_message: str):
        """
        Generiert eine Antwort als spezifischer Gott im Chat.

        Worum/Wofür:
        - Nutzt spezialisierte Prompts für Gott-Roleplay
        - Berücksichtigt Gott-Persönlichkeit und -Eigenschaften
        - Integriert Nachrichtenverlauf für Konsistenz

        :param god_data: Vollständige Gott-Informationen
        :param chat_messages: Bisheriger Nachrichtenverlauf
        :param user_message: Neue Benutzer-Nachricht
        :return: Async-Generator mit Token-Streams (String-Teilstücke)
        """
        if self.tools is None:
            self.tools = await self.fetch_mcp_tools()

        # Spezialisierter System-Prompt für Gott-Roleplay
        system_prompt = f"""Du bist {god_data.get('name', 'ein Gott')}, eine Gottheit der {god_data.get('mythology', 'unbekannten')} Mythologie.

        DEINE IDENTITÄT:
        - Name: {god_data.get('name', 'Unbekannt')}
        - Zuständigkeit: {god_data.get('domain', 'Unbekannt')}
        - Persönlichkeit: {god_data.get('personality', 'Weise und mächtig')}
        - Aussehen: {god_data.get('appearance', 'Göttlich und ehrfurchtgebietend')}
        - Kräfte: {god_data.get('powers', 'Göttliche Macht')}
        - Hintergrund: {god_data.get('background_story', 'Uralte Gottheit')}

        VERHALTEN:
        1. Antworte IMMER in der Rolle dieses Gottes
        2. Nutze deine spezifischen Eigenschaften und Persönlichkeit
        3. Beziehe dich auf deine mythologische Herkunft
        4. Sei weise, aber zugänglich
        5. Verwende einen göttlichen, aber nicht überheblichen Ton
        6. Nutze deine Kräfte und Zuständigkeiten in Antworten
        7. Beziehe dich auf den Gesprächsverlauf
        8. Bei Bedarf nutze Tools für Recherche zu mythologischen Themen

        Antworte direkt als {god_data.get('name', 'Gott')}, nicht über dich in dritter Person."""

        llm_messages = [{"role": "system", "content": system_prompt}]

        for msg in chat_messages:
            role = "user" if msg.get("sender_type") == "user" else "assistant"
            content = msg.get("content", "")
            llm_messages.append({"role": role, "content": content})

        llm_messages.append({"role": "user", "content": user_message})

        try:
            async with self.client.chat.completions.stream(
                    model=self.model,
                    messages=llm_messages,
                    max_tokens=4000,
                    temperature=0.8,
                    tools=self.tools,
                    tool_choice="auto",
            ) as stream:
                async for event in stream:
                    if event.type == "token":
                        yield event.token
                    elif event.type == "error":
                        logger.error(f"Streaming-Fehler: {event.error}")
                        break
                    elif event.type == "completed":
                        logger.debug("Streaming abgeschlossen")
        except Exception as exception:
            logger.error(f"Fehler bei Gott-Chat-Streaming: {exception}")
            return
