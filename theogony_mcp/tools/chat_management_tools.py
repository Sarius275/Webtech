"""
MCP-Tools für Chat-Management und Gott-Kommunikation.
Ermöglicht LLM die Verwaltung von Chats und das Rollenspiel als Götter.
"""
from typing import Dict, List, Optional, Any, Annotated
from fastmcp import Context
from pydantic import Field
from loguru import logger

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
        logger.info("ChatManagementTools initialisiert.")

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
            logger.info(f"Starte das Laden der Chat-Historie für Chat {chat_id}, request_id: {context.request_id}")
            await context.info(f"Lade Chat-Historie für Chat {chat_id}, request_id: {context.request_id}")

            messages = await self.backend_service.get_chat_messages(user_token, chat_id)
            logger.debug(f"Gesamtanzahl Nachrichten erhalten: {len(messages)} für Chat {chat_id}")

            if message_limit and len(messages) > message_limit:
                messages = messages[-message_limit:]
                logger.debug(f"Nachrichten auf die letzten {message_limit} begrenzt")

            await context.debug(f"Chat-Historie geladen: {len(messages)} Nachrichten, request_id: {context.request_id}")
            logger.info(f"Chat-Historie erfolgreich geladen für Chat {chat_id}")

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
            logger.exception(f"Fehler beim Laden der Chat-Historie für Chat {chat_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden der Chat-Historie: {chat_history_error}",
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
            logger.info(f"Starte das Laden des Gott-Kontexts für God {god_id}, Recherche: {include_mythology_research}, request_id: {context.request_id}")
            await context.info(f"Lade Gott-Kontext für God {god_id} mit Recherche: {include_mythology_research}, request_id: {context.request_id}")

            god = await self.backend_service.get_god_by_id(user_token, god_id)
            logger.debug(f"Gott-Daten abgerufen: {god}")

            research_context = {}

            if include_mythology_research:
                god_info = await self.wikipedia_service.get_god_information(
                    god.get("name", ""),
                    god.get("mythology", "")
                )
                research_context["wikipedia"] = god_info
                logger.debug(f"Wikipedia-Informationen abgerufen: {god_info.get('summary', 'Keine Zusammenfassung')}")

                deity_relations = await self.dbpedia_service.get_deity_relations(god.get("name", ""))
                research_context["dbpedia_relations"] = deity_relations
                logger.debug(f"DBpedia-Beziehungen abgerufen: {deity_relations}")

                mythology_context = await self.wikipedia_service.get_mythology_context(f"{god.get('mythology', '')} Mythologie")
                research_context["mythology_context"] = mythology_context
                logger.debug(f"Mythologie-Kontext abgerufen: {mythology_context}")

                await context.debug(f"Mythologie-Recherche für '{god.get('name')}' abgeschlossen, request_id: {context.request_id}")
                logger.info(f"Mythologie-Recherche abgeschlossen für '{god.get('name')}'")

            character_prompt = self._build_character_prompt(god, research_context)
            logger.debug(f"Character-Prompt erstellt: {character_prompt[:100]}...")  # nur die ersten 100 Zeichen loggen

            await context.info(f"Gott-Kontext für '{god.get('name')}' vollständig geladen, request_id: {context.request_id}")
            logger.info(f"Gott-Kontext erfolgreich geladen für '{god.get('name')}'")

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
            logger.exception(f"Fehler beim Laden des Gott-Kontexts für God {god_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden des Gott-Kontexts: {god_context_error}",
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

        wikipedia_info = research_context.get("wikipedia", {})
        if wikipedia_info.get("summary"):
            prompt += f"\n\nWIKIPEDIA-KONTEXT:\n{wikipedia_info['summary']}"
            logger.debug(f"Wikipedia-Kontext in Character-Prompt integriert für {god_name}")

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

        logger.debug(f"Rollenspiel-Anweisungen erstellt für {god.get('name', 'Unbekannter Gott')}")
        return instructions
