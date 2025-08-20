"""
MCP-Tools für Götter-Management.
Ermöglicht LLM die Erstellung, Bearbeitung und Verwaltung von Göttern.
"""
from typing import Dict, List, Optional, Any, Annotated
from mcp.server.fastmcp import Context
from pydantic import Field
from loguru import logger

from services.backend_api_service import BackendApiService
from services.wikipedia_service import WikipediaService
from services.dbpedia_service import DbpediaService


class GodManagementTools:
    """
    MCP-Tools für Götter-Management und -Erstellung.
    """

    def __init__(self, backend_service: BackendApiService, wikipedia_service: WikipediaService, dbpedia_service: DbpediaService):
        self.backend_service = backend_service
        self.wikipedia_service = wikipedia_service
        self.dbpedia_service = dbpedia_service

    async def list_user_gods(
        self,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Listet alle Götter des authentifizierten Benutzers auf.

        Tool für LLM um einen Überblick über existierende Götter zu bekommen.
        """
        try:
            await context.info(f"Lade Götter-Liste für Benutzer, request_id: {context.request_id}")

            gods = await self.backend_service.get_user_gods(user_token)

            await context.debug(f"Götter-Liste geladen: {len(gods)} Götter gefunden, request_id: {context.request_id}")

            return {
                "success": True,
                "gods_count": len(gods),
                "gods": gods,
                "request_id": str(context.request_id)
            }

        except Exception as gods_list_error:
            await context.error(f"Fehler beim Laden der Götter-Liste: {gods_list_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden der Götter-Liste: {gods_list_error}",
                "request_id": str(context.request_id)
            }

    async def get_god_details(
        self,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        god_id: Annotated[str, Field(description="ID des Gottes")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Holt detaillierte Informationen zu einem spezifischen Gott.

        Tool für LLM um Kontext über einen bestehenden Gott zu erhalten.
        """
        try:
            await context.info(f"Lade Details für Gott {god_id}, request_id: {context.request_id}")

            god = await self.backend_service.get_god_by_id(user_token, god_id)

            await context.debug(f"Gott-Details geladen für '{god.get('name', 'Unbekannt')}', request_id: {context.request_id}")

            return {
                "success": True,
                "god": god,
                "request_id": str(context.request_id)
            }

        except Exception as god_details_error:
            await context.error(f"Fehler beim Laden der Gott-Details für {god_id}: {god_details_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden der Gott-Details: {god_details_error}",
                "request_id": str(context.request_id)
            }

    async def create_god_with_context(
        self,
        context: Context,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        god_name: Annotated[str, Field(description="Name des neuen Gottes")],
        mythology: Annotated[str, Field(description="Mythologie (z.B. 'griechisch', 'nordisch', 'aegyptisch')")],
        domain: Annotated[str, Field(description="Zuständigkeitsbereich des Gottes")],
        personality: Annotated[Optional[str], Field(default=None, description="Persönlichkeit des Gottes")] = None,
        appearance: Annotated[Optional[str], Field(default=None, description="Aussehen des Gottes")] = None,
        powers: Annotated[Optional[str], Field(default=None, description="Kräfte und Fähigkeiten")] = None,
        background_story: Annotated[Optional[str], Field(default=None, description="Hintergrundgeschichte")] = None,
        description: Annotated[Optional[str], Field(default=None, description="Allgemeine Beschreibung")] = None,
        include_research: Annotated[bool, Field(default=True, description="Wikipedia/DBpedia-Recherche für Kontext einbeziehen")] = True,
    ) -> Dict[str, Any]:
        """
        Erstellt einen neuen Gott mit optionaler Wikipedia/DBpedia-Recherche für mythologischen Kontext.

        Tool für LLM um Götter basierend auf existierenden mythologischen Kontexten zu erstellen.
        """
        try:
            await context.info(f"Erstelle Gott '{god_name}' ({mythology}) mit Kontext-Recherche: {include_research}, request_id: {context.request_id}")

            research_context = {}

            if include_research:
                # Wikipedia-Kontext zur Mythologie
                mythology_context = await self.wikipedia_service.get_mythology_context(f"{mythology} Mythologie")
                research_context["mythology_context"] = mythology_context

                # Suche nach ähnlichen Göttern
                god_info = await self.wikipedia_service.get_god_information(god_name, mythology)
                research_context["god_research"] = god_info

                # DBpedia-Fakten zur Mythologie
                dbpedia_overview = await self.dbpedia_service.get_mythology_overview(mythology)
                research_context["dbpedia_facts"] = dbpedia_overview

                await context.debug(f"Kontext-Recherche für '{god_name}' abgeschlossen, request_id: {context.request_id}")

            # Gott-Daten zusammenstellen
            god_data = {
                "name": god_name,
                "mythology": mythology,
                "domain": domain,
                "personality": personality,
                "appearance": appearance,
                "powers": powers,
                "background_story": background_story,
                "description": description
            }

            # Gott erstellen
            created_god = await self.backend_service.create_god(user_token, god_data)

            await context.info(f"Gott '{god_name}' erfolgreich erstellt mit ID: {created_god.get('id')}, request_id: {context.request_id}")

            return {
                "success": True,
                "god": created_god,
                "research_context": research_context if include_research else None,
                "message": f"Gott '{god_name}' wurde erfolgreich erstellt",
                "request_id": str(context.request_id)
            }

        except Exception as god_creation_error:
            await context.error(f"Fehler bei der Gott-Erstellung für '{god_name}': {god_creation_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei der Gott-Erstellung: {god_creation_error}",
                "request_id": str(context.request_id)
            }

    async def update_god_with_context(
        self,
        context: Context,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        god_id: Annotated[str, Field(description="ID des zu bearbeitenden Gottes")],
        updated_fields: Annotated[Dict[str, Any], Field(description="Zu aktualisierende Felder als Dictionary")],
        research_updates: Annotated[bool, Field(default=False, description="Neue Recherche für Updates durchführen")] = False,
    ) -> Dict[str, Any]:
        """
        Aktualisiert einen bestehenden Gott mit optionaler neuer Kontext-Recherche.

        Tool für LLM um Götter basierend auf neuen Informationen zu erweitern oder zu korrigieren.
        """
        try:
            await context.info(f"Aktualisiere Gott {god_id} mit {len(updated_fields)} Feldern, request_id: {context.request_id}")

            research_context = {}

            if research_updates and "name" in updated_fields:
                new_name = updated_fields["name"]
                mythology = updated_fields.get("mythology", "")

                if mythology:
                    god_info = await self.wikipedia_service.get_god_information(new_name, mythology)
                    research_context["updated_research"] = god_info

                    await context.debug(f"Aktualisierte Recherche für '{new_name}' durchgeführt, request_id: {context.request_id}")

            updated_god = await self.backend_service.update_god(user_token, god_id, updated_fields)

            await context.info(f"Gott {god_id} erfolgreich aktualisiert, request_id: {context.request_id}")

            return {
                "success": True,
                "god": updated_god,
                "updated_fields": list(updated_fields.keys()),
                "research_context": research_context if research_updates else None,
                "message": f"Gott wurde erfolgreich aktualisiert",
                "request_id": str(context.request_id)
            }

        except Exception as god_update_error:
            await context.error(f"Fehler bei der Gott-Aktualisierung für {god_id}: {god_update_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei der Gott-Aktualisierung: {god_update_error}",
                "request_id": str(context.request_id)
            }

    async def delete_god(
        self,
        user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
        god_id: Annotated[str, Field(description="ID des zu löschenden Gottes")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Löscht einen Gott des authentifizierten Benutzers.

        Tool für LLM um Götter zu entfernen (nur nach expliziter Benutzer-Bestätigung).
        """
        try:
            await context.info(f"Lösche Gott {god_id}, request_id: {context.request_id}")

            await self.backend_service.delete_god(user_token, god_id)

            await context.info(f"Gott {god_id} erfolgreich gelöscht, request_id: {context.request_id}")

            return {
                "success": True,
                "message": f"Gott wurde erfolgreich gelöscht",
                "request_id": str(context.request_id)
            }

        except Exception as god_deletion_error:
            await context.error(f"Fehler beim Löschen von Gott {god_id}: {god_deletion_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Löschen des Gottes: {god_deletion_error}",
                "request_id": str(context.request_id)
            }
