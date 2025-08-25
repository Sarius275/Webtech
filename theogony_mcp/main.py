"""
Theogony MCP Server.
FastMCP-basierter Server für LLM-Tool-Aufrufe in der Theogony-Anwendung.
"""
import os
from typing import Dict, Optional, Any, Annotated
from starlette.responses import JSONResponse
from starlette.requests import Request
from fastmcp import FastMCP, Context
from pydantic import Field
from loguru import logger

from theogony_mcp.config import (
    APP_NAME,
    APP_VERSION,
    APP_DESCRIPTION,
    LOG_LEVEL,
    LOG_FILE
)
from theogony_mcp.services.backend_api_service import BackendApiService
from theogony_mcp.services.wikipedia_service import WikipediaService
from theogony_mcp.services.dbpedia_service import DbpediaService
from theogony_mcp.tools.god_management_tools import GodManagementTools
from theogony_mcp.tools.chat_management_tools import ChatManagementTools
from theogony_mcp.tools.research_tools import ResearchTools

logs_directory = os.path.dirname(LOG_FILE)
if logs_directory and not os.path.exists(logs_directory):
    os.makedirs(logs_directory, exist_ok=True)

logger.remove()
logger.add(
    LOG_FILE,
    rotation="1 day",
    retention="7 days",
    level=LOG_LEVEL,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    enqueue=True,
    backtrace=False,
    diagnose=False,
)
logger.add(
    lambda msg: print(msg, end=""),
    level=LOG_LEVEL,
    format="{time:HH:mm:ss} | {level} | {message}",
    colorize=True
)

logger.info(f"🏛️ {APP_NAME} v{APP_VERSION} wird initialisiert...")

# FastMCP-Server initialisieren
mcp_server = FastMCP(name=APP_NAME)

backend_service = BackendApiService()
wikipedia_service = WikipediaService()
dbpedia_service = DbpediaService()

god_tools = GodManagementTools(backend_service, wikipedia_service, dbpedia_service)
chat_tools = ChatManagementTools(backend_service, wikipedia_service, dbpedia_service)
research_tools = ResearchTools(wikipedia_service, dbpedia_service)


# ==================== MCP RESOURCES ====================

@mcp_server.resource(
    "resource://theogony-info",
    name="TheogonyMCPInfo",
    description="Grundlegende Informationen über den Theogony MCP Server",
    mime_type="application/json",
    tags={"info", "theogony"}
)
async def get_theogony_info(context: Context) -> Dict[str, Any]:
    """
    Stellt grundlegende Informationen über den Theogony MCP Server bereit.
    """
    await context.debug(f"Abruf von theogony_info, request_id: {context.request_id}")
    return {
        "server_name": APP_NAME,
        "server_version": APP_VERSION,
        "description": APP_DESCRIPTION,
        "available_tools": {
            "god_management": [
                "list_user_gods",
                "get_god_details",
                "create_god_with_context",
                "update_god_with_context",
                "delete_god"
            ],
            "chat_management": [
                "get_chat_history",
                "send_god_response",
                "get_god_context_for_chat",
                "create_new_chat",
                "list_user_chats"
            ],
            "research": [
                "search_wikipedia",
                "get_wikipedia_summary",
                "research_mythology",
                "research_deity",
                "search_mythological_concepts",
                "find_mythological_places"
            ]
        },
        "request_id": str(context.request_id)
    }


# ==================== GOD MANAGEMENT TOOLS ====================

@mcp_server.tool(
    name="list_user_gods",
    description="Listet alle Götter des authentifizierten Benutzers auf",
    tags={"gods", "management", "list"},
    annotations={
        "title": "Benutzer-Götter auflisten",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def list_user_gods_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    context: Context
) -> Dict[str, Any]:
    """Listet alle Götter des Benutzers auf."""
    return await god_tools.list_user_gods(user_token, context)


@mcp_server.tool(
    name="get_god_details",
    description="Holt detaillierte Informationen zu einem spezifischen Gott",
    tags={"gods", "details", "info"},
    annotations={
        "title": "Gott-Details abrufen",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def get_god_details_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_id: Annotated[str, Field(description="ID des Gottes")],
    context: Context
) -> Dict[str, Any]:
    """Holt Details zu einem spezifischen Gott."""
    return await god_tools.get_god_details(user_token, god_id, context)


@mcp_server.tool(
    name="create_god_with_context",
    description="Erstellt einen neuen Gott mit optionaler Wikipedia/DBpedia-Recherche",
    tags={"gods", "creation", "research"},
    annotations={
        "title": "Gott mit Kontext erstellen",
        "readOnlyHint": False,
        "openWorldHint": True
    }
)
async def create_god_with_context_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_name: Annotated[str, Field(description="Name des neuen Gottes")],
    mythology: Annotated[str, Field(description="Mythologie (z.B. 'griechisch', 'nordisch', 'aegyptisch')")],
    domain: Annotated[str, Field(description="Zuständigkeitsbereich des Gottes")],
    context: Context,
    personality: Annotated[Optional[str], Field(default=None, description="Persönlichkeit des Gottes")] = None,
    appearance: Annotated[Optional[str], Field(default=None, description="Aussehen des Gottes")] = None,
    powers: Annotated[Optional[str], Field(default=None, description="Kräfte und Fähigkeiten")] = None,
    background_story: Annotated[Optional[str], Field(default=None, description="Hintergrundgeschichte")] = None,
    description: Annotated[Optional[str], Field(default=None, description="Allgemeine Beschreibung")] = None,
    include_research: Annotated[bool, Field(default=True, description="Wikipedia/DBpedia-Recherche für Kontext einbeziehen")] = True
) -> Dict[str, Any]:
    """Erstellt neuen Gott mit mythologischem Kontext."""
    return await god_tools.create_god_with_context(
        context, user_token, god_name, mythology, domain, personality,
        appearance, powers, background_story, description, include_research
    )


@mcp_server.tool(
    name="update_god_with_context",
    description="Aktualisiert einen bestehenden Gott mit optionaler neuer Kontext-Recherche",
    tags={"gods", "update", "research"},
    annotations={
        "title": "Gott mit Kontext aktualisieren",
        "readOnlyHint": False,
        "openWorldHint": False
    }
)
async def update_god_with_context_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_id: Annotated[str, Field(description="ID des zu bearbeitenden Gottes")],
    updated_fields: Annotated[Dict[str, Any], Field(description="Zu aktualisierende Felder als Dictionary")],
    context: Context,
    research_updates: Annotated[bool, Field(default=False, description="Neue Recherche für Updates durchführen")] = False
) -> Dict[str, Any]:
    """Aktualisiert bestehenden Gott."""
    return await god_tools.update_god_with_context(context, user_token, god_id, updated_fields, research_updates)


@mcp_server.tool(
    name="delete_god",
    description="Löscht einen Gott des authentifizierten Benutzers",
    tags={"gods", "deletion"},
    annotations={
        "title": "Gott löschen",
        "readOnlyHint": False,
        "openWorldHint": False
    }
)
async def delete_god_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_id: Annotated[str, Field(description="ID des zu löschenden Gottes")],
    context: Context
) -> Dict[str, Any]:
    """Löscht einen Gott."""
    return await god_tools.delete_god(user_token, god_id, context)


# ==================== CHAT MANAGEMENT TOOLS ====================

@mcp_server.tool(
    name="get_chat_history",
    description="Holt die Chat-Historie für Kontext in Gott-Unterhaltungen",
    tags={"chat", "history", "context"},
    annotations={
        "title": "Chat-Historie abrufen",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def get_chat_history_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    chat_id: Annotated[str, Field(description="ID des Chats")],
    context: Context,
    message_limit: Annotated[Optional[int], Field(default=50, description="Maximale Anzahl der letzten Nachrichten")] = 50
) -> Dict[str, Any]:
    """Holt Chat-Historie."""
    return await chat_tools.get_chat_history(context, user_token, chat_id, message_limit)


@mcp_server.tool(
    name="send_god_response",
    description="Sendet eine Gott-Antwort in den Chat",
    tags={"chat", "response", "gods"},
    annotations={
        "title": "Gott-Antwort senden",
        "readOnlyHint": False,
        "openWorldHint": False
    }
)
async def send_god_response_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    chat_id: Annotated[str, Field(description="ID des Chats")],
    god_response: Annotated[str, Field(description="Antwort des Gottes")],
    context: Context
) -> Dict[str, Any]:
    """Sendet Gott-Antwort."""
    return await chat_tools.send_god_response(user_token, chat_id, god_response, context)


@mcp_server.tool(
    name="get_god_context_for_chat",
    description="Holt umfassenden Kontext über einen Gott für authentische Chat-Antworten",
    tags={"chat", "gods", "context", "research"},
    annotations={
        "title": "Gott-Kontext für Chat laden",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def get_god_context_for_chat_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_id: Annotated[str, Field(description="ID des Gottes")],
    context: Context,
    include_mythology_research: Annotated[bool, Field(default=True, description="Mythologie-Recherche für Kontext einbeziehen")] = True
) -> Dict[str, Any]:
    """Holt Gott-Kontext für Chat."""
    return await chat_tools.get_god_context_for_chat(context, user_token, god_id, include_mythology_research)


@mcp_server.tool(
    name="create_new_chat",
    description="Erstellt einen neuen Chat zwischen Benutzer und Gott",
    tags={"chat", "creation"},
    annotations={
        "title": "Neuen Chat erstellen",
        "readOnlyHint": False,
        "openWorldHint": True
    }
)
async def create_new_chat_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_id: Annotated[str, Field(description="ID des Gottes für den Chat")],
    chat_title: Annotated[str, Field(description="Titel des neuen Chats")],
    context: Context
) -> Dict[str, Any]:
    """Erstellt neuen Chat."""
    return await chat_tools.create_new_chat(user_token, god_id, chat_title, context)


@mcp_server.tool(
    name="list_user_chats",
    description="Listet alle Chats des Benutzers auf",
    tags={"chat", "list"},
    annotations={
        "title": "Benutzer-Chats auflisten",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def list_user_chats_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    context: Context
) -> Dict[str, Any]:
    """Listet Benutzer-Chats auf."""
    return await chat_tools.list_user_chats(user_token, context)


# ==================== RESEARCH TOOLS ====================

@mcp_server.tool(
    name="search_wikipedia",
    description="Sucht in Wikipedia nach Artikeln zu einem Thema",
    tags={"research", "wikipedia", "search"},
    annotations={
        "title": "Wikipedia durchsuchen",
        "readOnlyHint": True,
        "openWorldHint": True
    }
)
async def search_wikipedia_tool(
    search_query: Annotated[str, Field(description="Wikipedia-Suchbegriff")],
    context: Context,
    max_results: Annotated[int, Field(default=10, description="Maximale Anzahl Suchergebnisse")] = 10
) -> Dict[str, Any]:
    """Sucht in Wikipedia."""
    return await research_tools.search_wikipedia(context, search_query, max_results)


@mcp_server.tool(
    name="get_wikipedia_summary",
    description="Holt Wikipedia-Zusammenfassung für einen Artikel",
    tags={"research", "wikipedia", "summary"},
    annotations={
        "title": "Wikipedia-Zusammenfassung abrufen",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def get_wikipedia_summary_tool(
    article_title: Annotated[str, Field(description="Titel des Wikipedia-Artikels")],
    context: Context,
    sentence_count: Annotated[int, Field(default=3, description="Anzahl Sätze in der Zusammenfassung")] = 3
) -> Dict[str, Any]:
    """Holt Wikipedia-Zusammenfassung."""
    return await research_tools.get_wikipedia_summary(context, article_title, sentence_count)


@mcp_server.tool(
    name="research_mythology",
    description="Führt umfassende Recherche zu einer Mythologie durch (Wikipedia + DBpedia)",
    tags={"research", "mythology", "comprehensive"},
    annotations={
        "title": "Mythologie erforschen",
        "readOnlyHint": True,
        "openWorldHint": True
    }
)
async def research_mythology_tool(
    mythology_name: Annotated[str, Field(description="Name der Mythologie (z.B. 'Griechische Mythologie')")],
    context: Context
) -> Dict[str, Any]:
    """Forscht Mythologie."""
    return await research_tools.research_mythology(mythology_name, context)


@mcp_server.tool(
    name="research_deity",
    description="Führt spezifische Recherche zu einer Gottheit durch",
    tags={"research", "deity", "gods"},
    annotations={
        "title": "Gottheit erforschen",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def research_deity_tool(
    deity_name: Annotated[str, Field(description="Name der Gottheit")],
    mythology: Annotated[str, Field(description="Zugehörige Mythologie")],
    context: Context
) -> Dict[str, Any]:
    """Forscht Gottheit."""
    return await research_tools.research_deity(deity_name, mythology, context)


@mcp_server.tool(
    name="search_mythological_concepts",
    description="Sucht nach mythologischen Konzepten und Begriffen",
    tags={"research", "concepts", "mythology"},
    annotations={
        "title": "Mythologische Konzepte suchen",
        "readOnlyHint": True,
        "openWorldHint": True
    }
)
async def search_mythological_concepts_tool(
    concept: Annotated[str, Field(description="Mythologisches Konzept (z.B. 'Unterwelt', 'Schicksal')")],
    context: Context,
    culture: Annotated[Optional[str], Field(default=None, description="Spezifische Kultur (optional)")] = None
) -> Dict[str, Any]:
    """Sucht mythologische Konzepte."""
    return await research_tools.search_mythological_concepts(context, concept, culture)


@mcp_server.tool(
    name="find_mythological_places",
    description="Findet mythologische Orte einer bestimmten Mythologie",
    tags={"research", "places", "mythology"},
    annotations={
        "title": "Mythologische Orte finden",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def find_mythological_places_tool(
    mythology: Annotated[str, Field(description="Mythologie (z.B. 'Greek', 'Norse')")],
    context: Context
) -> Dict[str, Any]:
    """Findet mythologische Orte."""
    return await research_tools.find_mythological_places(mythology, context)

# ==================== MCP HEALTH CHECK ====================

@mcp_server.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """
    Leichter Healthcheck-Endpunkt für den MCP Server.

    Wofür: Externe Probes/Load-Balancer können den Service-Zustand prüfen,
    ohne teure Geschäftslogik auszulösen.
    """
    logger.info(f"Healthcheck aufgerufen von {request.client.host}")
    return JSONResponse({"status": "healthy", "message": f"{APP_NAME} läuft"})

# ==================== MAIN FUNCTION ====================

if __name__ == "__main__":
    logger.info(f"Starte {APP_NAME} v{APP_VERSION} auf 0.0.0.0:4200")

    # Server starten
    mcp_server.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=4200,
    )

# Server als ASGI-Anwendung bereitstellen für uvicorn
app = mcp_server.http_app(
    transport="streamable-http",
)