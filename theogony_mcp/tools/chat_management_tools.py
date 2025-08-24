"""
MCP-Tools für Chat-Management und Gott-Kommunikation.
Ermöglicht LLM die Verwaltung von Chats und das Rollenspiel als Götter.
"""
from typing import Dict, List, Optional, Any, Annotated
from fastmcp import Context
from pydantic import Field

from theogony_mcp.services.backend_api_service import BackendApiService
from theogony_mcp.services.wikipedia_service import WikipediaService
from theogony_mcp.services.dbpedia_service import DbpediaService


class ChatManagementTools:
    """
    MCP-Tools für Chat-Management und Gott-Kommunikation.
    """

    def __init__(self, backend_service: BackendApiService, wikipedia_service: WikipediaService, dbpedia_service: DbpediaService):
        self.backend_service = backend_service
        self.wikipedia_service = wikipedia_service
        self.dbpedia_service = dbpedia_service

    async def get_chat_history(
        self,
        context: Context,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        chat_id: Annotated[str, Field(description="ID des Chats")],
        message_limit: Annotated[Optional[int], Field(default=50, description="Maximale Anzahl der letzten Nachrichten")] = 50,
    ) -> Dict[str, Any]:
        """
        Holt die Chat-Historie für Kontext in Gott-Unterhaltungen.

        Tool für LLM um vorherige Gespräche zu verstehen und konsistent zu antworten.
        """
        try:
            await context.info(f"Lade Chat-Historie für Chat {chat_id}, request_id: {context.request_id}")

            messages = await self.backend_service.get_chat_messages(user_token, chat_id)

            # Limitiere Nachrichten falls gewünscht
            if message_limit and len(messages) > message_limit:
                messages = messages[-message_limit:]

            await context.debug(f"Chat-Historie geladen: {len(messages)} Nachrichten, request_id: {context.request_id}")

            return {
                "success": True,
                "chat_id": chat_id,
                "message_count": len(messages),
                "messages": messages,
                "limited_to": message_limit if message_limit else None,
                "request_id": str(context.request_id)
            }

        except Exception as chat_history_error:
            await context.error(f"Fehler beim Laden der Chat-Historie für {chat_id}: {chat_history_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden der Chat-Historie: {chat_history_error}",
                "request_id": str(context.request_id)
            }

    async def send_god_response(
        self,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        chat_id: Annotated[str, Field(description="ID des Chats")],
        god_response: Annotated[str, Field(description="Antwort des Gottes")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Sendet eine Gott-Antwort in den Chat.

        Tool für LLM um als Gott zu antworten und die Nachricht zu speichern.
        """
        try:
            await context.info(f"Sende Gott-Antwort in Chat {chat_id}, request_id: {context.request_id}")

            message_data = {
                "content": god_response,
                "sender_type": "god"
            }

            sent_message = await self.backend_service.send_chat_message(user_token, chat_id, message_data)

            await context.debug(f"Gott-Antwort erfolgreich gesendet, Nachrichten-ID: {sent_message.get('id')}, request_id: {context.request_id}")

            return {
                "success": True,
                "message": sent_message,
                "response_preview": god_response[:100] + "..." if len(god_response) > 100 else god_response,
                "request_id": str(context.request_id)
            }

        except Exception as send_response_error:
            await context.error(f"Fehler beim Senden der Gott-Antwort in Chat {chat_id}: {send_response_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Senden der Gott-Antwort: {send_response_error}",
                "request_id": str(context.request_id)
            }

    async def get_god_context_for_chat(
        self,
        context: Context,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        god_id: Annotated[str, Field(description="ID des Gottes")],
        include_mythology_research: Annotated[bool, Field(default=True, description="Mythologie-Recherche für Kontext einbeziehen")] = True,
    ) -> Dict[str, Any]:
        """
        Holt umfassenden Kontext über einen Gott für authentische Chat-Antworten.

        Tool für LLM um sich in die Rolle des Gottes zu versetzen und fundiert zu antworten.
        """
        try:
            await context.info(f"Lade Gott-Kontext für God {god_id} mit Recherche: {include_mythology_research}, request_id: {context.request_id}")

            # Gott-Details vom Backend
            god = await self.backend_service.get_god_by_id(user_token, god_id)

            research_context = {}

            if include_mythology_research:
                # Wikipedia-Informationen zum Gott
                god_info = await self.wikipedia_service.get_god_information(
                    god.get("name", ""),
                    god.get("mythology", "")
                )
                research_context["wikipedia"] = god_info

                # DBpedia-Beziehungen und Fakten
                deity_relations = await self.dbpedia_service.get_deity_relations(god.get("name", ""))
                research_context["dbpedia_relations"] = deity_relations

                # Mythologie-Kontext
                mythology_context = await self.wikipedia_service.get_mythology_context(f"{god.get('mythology', '')} Mythologie")
                research_context["mythology_context"] = mythology_context

                await context.debug(f"Mythologie-Recherche für '{god.get('name')}' abgeschlossen, request_id: {context.request_id}")

            # Charakterisierungs-Prompt für LLM erstellen
            character_prompt = self._build_character_prompt(god, research_context)

            await context.info(f"Gott-Kontext für '{god.get('name')}' vollständig geladen, request_id: {context.request_id}")

            return {
                "success": True,
                "god": god,
                "research_context": research_context if include_mythology_research else None,
                "character_prompt": character_prompt,
                "roleplay_instructions": self._build_roleplay_instructions(god),
                "request_id": str(context.request_id)
            }

        except Exception as god_context_error:
            await context.error(f"Fehler beim Laden des Gott-Kontexts für {god_id}: {god_context_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden des Gott-Kontexts: {god_context_error}",
                "request_id": str(context.request_id)
            }

    async def create_new_chat(
        self,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        god_id: Annotated[str, Field(description="ID des Gottes für den Chat")],
        chat_title: Annotated[str, Field(description="Titel des neuen Chats")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Erstellt einen neuen Chat zwischen Benutzer und Gott.

        Tool für LLM um neue Chat-Sitzungen zu initialisieren.
        """
        try:
            await context.info(f"Erstelle neuen Chat mit Gott {god_id}, Titel: '{chat_title}', request_id: {context.request_id}")

            chat_data = {
                "god_id": god_id,
                "title": chat_title
            }

            created_chat = await self.backend_service.create_chat(user_token, chat_data)

            await context.info(f"Neuer Chat erstellt mit ID: {created_chat.get('id')}, request_id: {context.request_id}")

            return {
                "success": True,
                "chat": created_chat,
                "message": f"Neuer Chat '{chat_title}' wurde erfolgreich erstellt",
                "request_id": str(context.request_id)
            }

        except Exception as chat_creation_error:
            await context.error(f"Fehler bei der Chat-Erstellung mit Gott {god_id}: {chat_creation_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei der Chat-Erstellung: {chat_creation_error}",
                "request_id": str(context.request_id)
            }

    async def list_user_chats(
        self,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Listet alle Chats des Benutzers auf.

        Tool für LLM um verfügbare Chat-Sitzungen zu überblicken.
        """
        try:
            await context.info(f"Lade Chats-Liste für Benutzer, request_id: {context.request_id}")

            chats = await self.backend_service.get_user_chats(user_token)

            await context.debug(f"Chats-Liste geladen: {len(chats)} Chats gefunden, request_id: {context.request_id}")

            return {
                "success": True,
                "chat_count": len(chats),
                "chats": chats,
                "request_id": str(context.request_id)
            }

        except Exception as chats_list_error:
            await context.error(f"Fehler beim Laden der Chats-Liste: {chats_list_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden der Chats-Liste: {chats_list_error}",
                "request_id": str(context.request_id)
            }

    def _build_character_prompt(self, god: Dict[str, Any], research_context: Dict[str, Any]) -> str:
        """
        Erstellt Charakterisierungs-Prompt für LLM-Rollenspiel.
        """
        god_name = god.get("name", "Unbekannter Gott")
        mythology = god.get("mythology", "Unbekannte Mythologie")
        domain = god.get("domain", "Unbekannter Bereich")
        personality = god.get("personality", "")
        appearance = god.get("appearance", "")
        powers = god.get("powers", "")
        background_story = god.get("background_story", "")

        prompt = f"""Du bist {god_name}, ein Gott aus der {mythology}.

CHARAKTEREIGENSCHAFTEN:
- Zuständigkeitsbereich: {domain}
- Persönlichkeit: {personality or 'Nicht spezifiziert'}
- Aussehen: {appearance or 'Nicht spezifiziert'}
- Kräfte: {powers or 'Nicht spezifiziert'}
- Hintergrundgeschichte: {background_story or 'Nicht spezifiziert'}

ROLLENSPIEL-RICHTLINIEN:
- Antworte immer in der Rolle von {god_name}
- Bleibe dem Charakter und der Mythologie treu
- Nutze einen göttlichen, aber zugänglichen Sprachstil
- Beziehe dich auf deine Domäne und Kräfte
- Sei konsistent mit der etablierten Persönlichkeit"""

        # Wikipedia-Kontext hinzufügen falls verfügbar
        wikipedia_info = research_context.get("wikipedia", {})
        if wikipedia_info.get("summary"):
            prompt += f"\n\nWIKIPEDIA-KONTEXT:\n{wikipedia_info['summary']}"

        return prompt

    def _build_roleplay_instructions(self, god: Dict[str, Any]) -> List[str]:
        """
        Erstellt spezifische Rollenspiel-Anweisungen.
        """
        instructions = [
            f"Sprich als {god.get('name', 'der Gott')} in der ersten Person",
            f"Beziehe dich auf deine Rolle als Gott des/der {god.get('domain', 'unbekannten Bereichs')}",
            "Verwende einen würdevollen aber freundlichen Ton",
            "Sei hilfreich aber behalte göttliche Autorität",
            "Nutze gelegentlich mythologische Referenzen aus deiner Tradition"
        ]

        if god.get("personality"):
            instructions.append(f"Zeige deine Persönlichkeit: {god['personality']}")

        if god.get("powers"):
            instructions.append(f"Erwähne gelegentlich deine Kräfte: {god['powers']}")

        return instructions
