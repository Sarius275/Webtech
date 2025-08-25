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
        Erstellt einen neuen Gott mit LLM-Unterstützung und Wikipedia-Recherche.

        Worum/Wofür:
        - Nutzt spezialisierte Prompts für Götter-Erstellung
        - Integriert Wikipedia-Recherche für authentische mythologische Details
        - Generiert vollständige Gott-Eigenschaften automatisch

        :param user_token: JWT-Token für MCP-Tool-Aufrufe
        :param basic_concept: Grundkonzept des Gottes (vom Benutzer)
        :param mythology: Gewählte Mythologie
        :param domain: Zuständigkeitsbereich
        :return: Dict mit Gott-Eigenschaften oder None bei Fehler
        """
        try:
            if self.tools is None:
                self.tools = await self.fetch_mcp_tools()

            # Spezialisierter System-Prompt für Götter-Erstellung
            system_prompt = f"""Du bist ein Experte für Mythologie und Götter-Erschaffung.

            AUFGABE: Erstelle einen detaillierten, authentischen Gott für die {mythology} Mythologie.

            RICHTLINIEN:
            1. Nutze Wikipedia-Recherche um authentische mythologische Details zu finden
            2. Der Gott soll zum Zuständigkeitsbereich "{domain}" passen
            3. Erstelle eine konsistente, glaubwürdige Persönlichkeit
            4. Integriere kulturell passende Elemente der {mythology} Mythologie
            5. Erfinde einen Namen, der zur Mythologie passt

            AUSGABEFORMAT (JSON):
            {{
                "name": "Name des Gottes",
                "description": "Kurze, prägnante Beschreibung",
                "personality": "Detaillierte Persönlichkeitsbeschreibung",
                "appearance": "Physisches Aussehen und Attribute",
                "powers": "Spezifische Kräfte und Fähigkeiten",
                "background_story": "Hintergrundgeschichte und Ursprung",
                "mythology_context": "Wie der Gott in die {mythology} Mythologie passt"
            }}

            Verwende Tools für Recherche, aber antworte NUR mit dem JSON-Format."""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Erstelle einen Gott für die {mythology} Mythologie mit dem Konzept: {basic_concept}. Zuständigkeitsbereich: {domain}"}
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=8000,
                temperature=0.8,  # Höhere Kreativität für Erstellung
                tools=self.tools,
                tool_choice="auto",
            )

            message = response.choices[0].message

            # Tool-Aufrufe verarbeiten
            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    import json
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}

                    # User-Token zu args hinzufügen für MCP-Tools
                    if "user_token" not in args:
                        args["user_token"] = user_token

                    result = await self.call_mcp_tool(tool_name, args)

                    # Follow-up mit Tool-Ergebnis
                    followup_response = await self.client.chat.completions.create(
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
                        max_tokens=8000,
                        temperature=0.8,
                    )

                    content = followup_response.choices[0].message.content
                    if content:
                        import json
                        try:
                            return json.loads(content.strip())
                        except json.JSONDecodeError:
                            logger.warning("LLM-Antwort war kein gültiges JSON")
                            return None

            # Direkte Antwort ohne Tools
            if message.content:
                import json
                try:
                    return json.loads(message.content.strip())
                except json.JSONDecodeError:
                    logger.warning("LLM-Antwort war kein gültiges JSON")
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

        Worum/Wofür:
        - Nutzt spezialisierte Prompts für Götter-Verbesserung
        - Berücksichtigt bestehende Eigenschaften
        - Fügt gezielt neue Details hinzu

        :param user_token: JWT-Token für MCP-Tool-Aufrufe
        :param god_data: Bestehende Gott-Daten
        :param enhancement_request: Spezifische Verbesserungsanfrage
        :return: Aktualisierte Gott-Eigenschaften oder None bei Fehler
        """
        try:
            if self.tools is None:
                self.tools = await self.fetch_mcp_tools()

            system_prompt = f"""Du bist ein Experte für Mythologie und Götter-Entwicklung.

            AUFGABE: Verbessere und erweitere einen bestehenden Gott basierend auf einer spezifischen Anfrage.

            BESTEHENDER GOTT:
            Name: {god_data.get('name', 'Unbekannt')}
            Mythologie: {god_data.get('mythology', 'Unbekannt')}
            Domain: {god_data.get('domain', 'Unbekannt')}
            Beschreibung: {god_data.get('description', 'Keine')}
            Persönlichkeit: {god_data.get('personality', 'Keine')}
            Aussehen: {god_data.get('appearance', 'Keine')}
            Kräfte: {god_data.get('powers', 'Keine')}
            Hintergrund: {god_data.get('background_story', 'Keine')}

            RICHTLINIEN:
            1. Behalte die Kern-Identität des Gottes bei
            2. Verbessere nur die angeforderten Aspekte
            3. Stelle mythologische Konsistenz sicher
            4. Nutze Wikipedia-Recherche für authentische Details

            AUSGABEFORMAT (JSON mit ALLEN Feldern):
            {{
                "name": "Aktueller oder verbesserter Name",
                "description": "Aktuelle oder verbesserte Beschreibung",
                "personality": "Aktuelle oder verbesserte Persönlichkeit",
                "appearance": "Aktuelles oder verbessertes Aussehen",
                "powers": "Aktuelle oder verbesserte Kräfte",
                "background_story": "Aktuelle oder verbesserte Hintergrundgeschichte"
            }}"""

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

            # Tool-Aufrufe verarbeiten
            if message.tool_calls:
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    import json
                    args = json.loads(tool_call.function.arguments) if tool_call.function.arguments else {}

                    if "user_token" not in args:
                        args["user_token"] = user_token

                    result = await self.call_mcp_tool(tool_name, args)

                    followup_response = await self.client.chat.completions.create(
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
                        max_tokens=6000,
                        temperature=0.7,
                    )

                    content = followup_response.choices[0].message.content
                    if content:
                        import json
                        try:
                            return json.loads(content.strip())
                        except json.JSONDecodeError:
                            logger.warning("LLM-Antwort war kein gültiges JSON")
                            return None

            if message.content:
                import json
                try:
                    return json.loads(message.content.strip())
                except json.JSONDecodeError:
                    logger.warning("LLM-Antwort war kein gültiges JSON")
                    return None

            return None

        except Exception as exception:
            logger.error(f"Fehler bei Gott-Verbesserung: {exception}")
            return None

    async def generate_god_chat_response(self,
                                         god_data: Dict[str, Any],
                                         chat_messages: List[Dict[str, Any]],
                                         user_message: str) -> Optional[str]:
        """
        Generiert eine Antwort als spezifischer Gott im Chat.

        Worum/Wofür:
        - Nutzt spezialisierte Prompts für Gott-Roleplay
        - Berücksichtigt Gott-Persönlichkeit und -Eigenschaften
        - Integriert Nachrichtenverlauf für Konsistenz

        :param god_data: Vollständige Gott-Informationen
        :param chat_messages: Bisheriger Nachrichtenverlauf
        :param user_message: Neue Benutzer-Nachricht
        :return: Gott-Antwort als String oder None bei Fehler
        """
        try:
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

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=llm_messages,
                max_tokens=4000,
                temperature=0.8,  # Kreativität für Roleplay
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

                    followup_response = await self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            *llm_messages,
                            message,
                            {
                                "role": "function",
                                "tool_call_id": tool_call.id,
                                "content": str(result),
                            },
                        ],
                        max_tokens=4000,
                        temperature=0.8,
                    )

                    return followup_response.choices[0].message.content.strip() if followup_response.choices[0].message.content else None

            return message.content.strip() if message.content else None

        except Exception as exception:
            logger.error(f"Fehler bei Gott-Chat-Antwort: {exception}")
            return None

