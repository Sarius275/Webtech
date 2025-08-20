"""
MCP-Client für die Kommunikation zwischen Frontend und MCP-Server.
Ermöglicht LLM-Tool-Aufrufe für Götter-Erstellung und Chat-Funktionalität.

Warum/Wofür: Kapselt HTTP-Aufrufe an den MCP-Server, sodass das UI
ohne Protokolldetails auskommt und Fehler konsistent geloggt werden.
"""
import requests
from typing import Dict, List, Optional, Any
from loguru import logger

from theogony.config import MCP_BASE_URL


class MCPClient:
    """
    Client für die Kommunikation mit dem Theogony MCP-Server.

    Warum/Wofür:
    - Abstrahiert Tool-Aufrufe (create_god, research, etc.)
    - Einheitliche Timeout-/Fehlerbehandlung und Logging
    """

    def __init__(self):
        self.base_url = MCP_BASE_URL.rstrip("/")
        self.timeout = 30

    async def _call_mcp_tool(
        self,
        tool_name: str,
        tool_arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Führt MCP-Tool-Aufruf aus.

        Warum: Zentrale Stelle für HTTP-Requests inkl. Fehler-/Statushandling.

        Args:
            tool_name: Name des MCP-Tools
            tool_arguments: Argumente für das Tool

        Returns:
            Dict[str, Any]: Tool-Antwort
        """
        try:
            url = f"{self.base_url}/tools/{tool_name}"

            response = requests.post(
                url,
                json=tool_arguments,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )

            response.raise_for_status()
            return response.json()

        except requests.RequestException as request_error:
            logger.exception(f"MCP-Tool-Aufruf fehlgeschlagen für '{tool_name}': {request_error}")
            return {
                "success": False,
                "error": f"MCP-Server nicht erreichbar: {request_error}"
            }
        except Exception as general_error:
            logger.exception(f"Unerwarteter Fehler bei MCP-Tool '{tool_name}': {general_error}")
            return {
                "success": False,
                "error": f"Unerwarteter Fehler: {general_error}"
            }

    async def create_god_with_research(
        self,
        user_token: str,
        god_name: str,
        mythology: str,
        domain: str,
        personality: Optional[str] = None,
        appearance: Optional[str] = None,
        powers: Optional[str] = None,
        background_story: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Erstellt einen Gott mit automatischer Wikipedia/DBpedia-Recherche.
        """
        tool_arguments = {
            "user_token": user_token,
            "god_name": god_name,
            "mythology": mythology,
            "domain": domain,
            "personality": personality,
            "appearance": appearance,
            "powers": powers,
            "background_story": background_story,
            "description": description,
            "include_research": True
        }

        return await self._call_mcp_tool("create_god_with_context", tool_arguments)

    async def get_god_context_for_chat(
        self,
        user_token: str,
        god_id: str
    ) -> Dict[str, Any]:
        """
        Holt umfassenden Gott-Kontext für Chat-Antworten.
        """
        tool_arguments = {
            "user_token": user_token,
            "god_id": god_id,
            "include_mythology_research": True
        }

        return await self._call_mcp_tool("get_god_context_for_chat", tool_arguments)

    async def send_god_response(
        self,
        user_token: str,
        chat_id: str,
        god_response: str
    ) -> Dict[str, Any]:
        """
        Sendet Gott-Antwort in Chat.
        """
        tool_arguments = {
            "user_token": user_token,
            "chat_id": chat_id,
            "god_response": god_response
        }

        return await self._call_mcp_tool("send_god_response", tool_arguments)

    async def research_mythology(
        self,
        mythology_name: str
    ) -> Dict[str, Any]:
        """
        Führt umfassende Mythologie-Recherche durch.
        """
        tool_arguments = {
            "mythology_name": mythology_name
        }

        return await self._call_mcp_tool("research_mythology", tool_arguments)


class LLMClient:
    """
    Client für LLM-Kommunikation über MCP-Tools.

    Warum/Wofür:
    - Orchestriert God-Chat und -Erstellung
    - Trennt Promptaufbereitung und Versand vom UI-Code
    """

    def __init__(self):
        self.mcp_client = MCPClient()

    async def generate_god_response(
        self,
        user_token: str,
        god_id: str,
        chat_id: str,
        user_message: str,
        chat_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generiert authentische Gott-Antwort basierend auf Kontext und Historie.

        Args:
            user_token: JWT-Token des Benutzers
            god_id: ID des Gottes
            chat_id: ID des Chats
            user_message: Neue Nachricht des Benutzers
            chat_history: Bisherige Chat-Historie

        Returns:
            Dict[str, Any]: Generierte Gott-Antwort
        """
        try:
            # 1. Gott-Kontext laden
            god_context_result = await self.mcp_client.get_god_context_for_chat(
                user_token, god_id
            )

            if not god_context_result.get("success"):
                return {
                    "success": False,
                    "error": "Gott-Kontext konnte nicht geladen werden"
                }

            god_context = god_context_result.get("god", {})
            character_prompt = god_context_result.get("character_prompt", "")
            roleplay_instructions = god_context_result.get("roleplay_instructions", [])

            # 2. Chat-Historie formatieren
            history_text = self._format_chat_history(chat_history)

            # 3. LLM-Prompt erstellen
            llm_prompt = self._build_god_response_prompt(
                god_context, character_prompt, roleplay_instructions,
                history_text, user_message
            )

            # 4. LLM-Antwort generieren (Platzhalter)
            god_response = self._simulate_god_response(god_context, user_message)

            # 5. Antwort über MCP senden
            send_result = await self.mcp_client.send_god_response(
                user_token, chat_id, god_response
            )

            if send_result.get("success"):
                return {
                    "success": True,
                    "god_response": god_response,
                    "message": send_result.get("message", {})
                }
            else:
                return {
                    "success": False,
                    "error": "Antwort konnte nicht gesendet werden"
                }

        except Exception as generation_error:
            logger.exception(f"Fehler bei Gott-Antwort-Generierung: {generation_error}")
            return {
                "success": False,
                "error": f"Fehler bei der Antwort-Generierung: {generation_error}"
            }

    def _format_chat_history(self, chat_history: List[Dict[str, Any]]) -> str:
        """Formatiert Chat-Historie für LLM-Prompt."""
        if not chat_history:
            return "Dies ist der Beginn eures Gesprächs."

        formatted_messages = []
        for message in chat_history[-10:]:  # Letzte 10 Nachrichten
            sender = "Du" if message.get("sender_type") == "god" else "Sterblicher"
            content = message.get("message", "")
            formatted_messages.append(f"{sender}: {content}")

        return "\n".join(formatted_messages)

    def _build_god_response_prompt(
        self,
        god_context: Dict[str, Any],
        character_prompt: str,
        roleplay_instructions: List[str],
        history_text: str,
        user_message: str
    ) -> str:
        """Erstellt LLM-Prompt für Gott-Antwort."""
        god_name = god_context.get("name", "Unbekannter Gott")
        mythology = god_context.get("mythology", "")
        domain = god_context.get("domain", "")

        prompt = f"""
{character_prompt}

ROLLENSPIEL-KONTEXT:
- Du bist {god_name} aus der {mythology}
- Deine Domäne: {domain}
- Antworte IMMER in der Rolle dieses Gottes
- Bleibe authentisch zur Mythologie und Persönlichkeit

BISHERIGES GESPRÄCH:
{history_text}

NEUE NACHRICHT VOM STERBLICHEN:
{user_message}

ANWEISUNGEN:
{chr(10).join(roleplay_instructions)}

Antworte als {god_name} auf die neue Nachricht. Sei authentisch, würdevoll aber zugänglich.
"""
        return prompt

    def _simulate_god_response(
        self,
        god_context: Dict[str, Any],
        user_message: str
    ) -> str:
        """
        Simuliert intelligente Gott-Antwort basierend auf Kontext.
        In der echten Implementation würde hier der LLM-Aufruf stehen.
        """
        god_name = god_context.get("name", "Göttliches Wesen")
        domain = god_context.get("domain", "göttlichen Bereichen")
        personality = god_context.get("personality", "weise und gütig")

        # Einfache kontextbasierte Antworten
        if "hilfe" in user_message.lower() or "help" in user_message.lower():
            return f"Sterbliche/r, ich bin {god_name}, Herrscher über {domain}. Meine {personality} Natur führt mich dazu, dir zu helfen. Was bedrückt dich?"

        elif "wer bist du" in user_message.lower() or "who are you" in user_message.lower():
            return f"Ich bin {god_name}, mächtig in {domain}. Meine Persönlichkeit ist {personality}, und ich wache über die Belange meiner Domäne."

        elif "danke" in user_message.lower() or "thank" in user_message.lower():
            return f"Deine Dankbarkeit ehrt mich, Sterbliche/r. Als {god_name} ist es meine Aufgabe, über {domain} zu wachen und zu helfen."

        else:
            return f"Als {god_name}, Wächter über {domain}, höre ich deine Worte. Meine {personality} Natur lässt mich mit Bedacht antworten. Erzähle mir mehr von deinen Anliegen, Sterbliche/r."


# Globale Instanzen für das Frontend
mcp_client = MCPClient()
llm_client = LLMClient()
