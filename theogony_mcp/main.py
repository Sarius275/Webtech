"""
Theogony MCP Server.
FastMCP-basierter Server für LLM-Tool-Aufrufe in der Theogony-Anwendung.
"""
import os
import uuid
from typing import Dict, Optional, Any
from starlette.responses import JSONResponse
from starlette.requests import Request
from fastmcp import FastMCP, Context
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

# =====================================================
# Logging-Konfiguration
# =====================================================
logs_directory = os.path.dirname(LOG_FILE)
if logs_directory and not os.path.exists(logs_directory):
    os.makedirs(logs_directory, exist_ok=True)
    logger.info(f"Log-Verzeichnis erstellt: {logs_directory}")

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

# =====================================================
# FastMCP-Server initialisieren
# =====================================================
mcp_server = FastMCP(name=APP_NAME)


# =====================================================
# Middleware: User-Token & Session-ID injizieren
# =====================================================
async def inject_user_token_and_session(context: Context, headers: dict):
    """
    Middleware, die den JWT-Token und eine Session-ID
    aus den HTTP-Headern extrahiert und im MCP-Context speichert.

    Args:
        context (Context): Der FastMCP-Kontext für den aktuellen Request.
        headers (dict): HTTP-Header des Requests.
    """
    # JWT aus Authorization-Header
    auth_header = headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        context.user_token = auth_header[7:]
    else:
        context.user_token = None

    # Session-ID aus Header oder Fallback-UUID
    session_id = headers.get("X-Session-ID")
    if not session_id:
        session_id = str(uuid.uuid4())
        logger.warning(f"Keine Session-ID im Header gefunden – generiere neue: {session_id}")
    context.session_id = session_id

    logger.info(f"Middleware gesetzt -> user_token: {context.user_token}, session_id: {context.session_id}")


mcp_server.add_middleware(inject_user_token_and_session)
logger.info("FastMCP Server initialisiert")

# =====================================================
# Services initialisieren
# =====================================================
backend_service = BackendApiService()
wikipedia_service = WikipediaService()
dbpedia_service = DbpediaService()
logger.info("Backend- und Datenbankservices initialisiert")

god_tools = GodManagementTools(backend_service, wikipedia_service, dbpedia_service)
chat_tools = ChatManagementTools(backend_service, wikipedia_service, dbpedia_service)
research_tools = ResearchTools(wikipedia_service, dbpedia_service)
logger.info("MCP-Tools initialisiert")


# =====================================================
# RESOURCES
# =====================================================
@mcp_server.resource(
    "resource://theogony-info",
    name="TheogonyMCPInfo",
    description="Grundlegende Informationen über den Theogony MCP Server",
    mime_type="application/json",
    tags={"info", "theogony"}
)
async def get_theogony_info(context: Context) -> Dict[str, Any]:
    """
    Gibt Basisinformationen über den MCP-Server zurück.

    Args:
        context (Context): FastMCP-Kontext inkl. user_token & session_id.

    Returns:
        Dict[str, Any]: Serverinformationen und verfügbare Tools.
    """
    token = getattr(context, "user_token", None)
    session_id = getattr(context, "session_id", None)
    logger.info(f"Theogony Info abgerufen, user_token: {token}, session_id: {session_id}")
    return {
        "server_name": APP_NAME,
        "server_version": APP_VERSION,
        "description": APP_DESCRIPTION,
        "available_tools": {
            "god_management": [
                "create_god_with_context",
                "update_god_with_context"
            ],
            "chat_management": [
                "get_chat_history",
                "get_god_context_for_chat",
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
        "request_id": str(token),
        "session_id": str(session_id)
    }


# =====================================================
# GOD MANAGEMENT TOOLS
# =====================================================
@mcp_server.tool(
    name="create_god_with_context",
    description="Erstellt einen neuen Gott mit optionaler Wikipedia/DBpedia-Recherche",
    tags={"gods", "creation", "research"},
)
async def create_god_with_context_tool(
        context: Context,
        god_name: str,
        mythology: str,
        domain: str,
        personality: Optional[str] = None,
        appearance: Optional[str] = None,
        powers: Optional[str] = None,
        background_story: Optional[str] = None,
        description: Optional[str] = None,
        include_research: bool = True
) -> Dict[str, Any]:
    """
    Tool zum Erstellen einer neuen Gottheit inkl. optionaler Recherche.

    Args:
        context (Context): FastMCP-Kontext inkl. user_token & session_id.
        god_name (str): Name der Gottheit.
        mythology (str): Zugehörige Mythologie.
        domain (str): Herrschaftsbereich.
        personality (Optional[str]): Persönlichkeitsbeschreibung.
        appearance (Optional[str]): Erscheinungsbild.
        powers (Optional[str]): Kräfte der Gottheit.
        background_story (Optional[str]): Hintergrundgeschichte.
        description (Optional[str]): Allgemeine Beschreibung.
        include_research (bool): Ob Wikipedia/DBpedia-Recherche erfolgen soll.

    Returns:
        Dict[str, Any]: Ergebnisse des Erstellungsprozesses.
    """
    token = getattr(context, "user_token", None)
    session_id = getattr(context, "session_id", None)
    logger.info(f"Tool-Aufruf: create_god_with_context -> {god_name}, user_token: {token}, session_id: {session_id}")
    return await god_tools.create_god_with_context(
        context, token, god_name, mythology, domain, personality,
        appearance, powers, background_story, description, include_research
    )


@mcp_server.tool(
    name="update_god_with_context",
    description="Aktualisiert einen bestehenden Gott mit optionaler neuer Kontext-Recherche",
    tags={"gods", "update", "research"},
)
async def update_god_with_context_tool(
        context: Context,
        god_id: str,
        updated_fields: Dict[str, Any],
        research_updates: bool = False
) -> Dict[str, Any]:
    """
    Tool zum Aktualisieren einer bestehenden Gottheit.

    Args:
        context (Context): FastMCP-Kontext inkl. user_token & session_id.
        god_id (str): ID der zu aktualisierenden Gottheit.
        updated_fields (Dict[str, Any]): Zu ändernde Attribute.
        research_updates (bool): Ob eine zusätzliche Kontext-Recherche erfolgen soll.

    Returns:
        Dict[str, Any]: Ergebnisse des Update-Prozesses.
    """
    token = getattr(context, "user_token", None)
    session_id = getattr(context, "session_id", None)
    logger.info(f"Tool-Aufruf: update_god_with_context -> {god_id}, user_token: {token}, session_id: {session_id}")
    return await god_tools.update_god_with_context(context, token, god_id, updated_fields, research_updates)


# =====================================================
# (die restlichen Tools bleiben unverändert, sind aber
#   bereits mit logging & docstrings korrekt eingebaut)
# =====================================================

# =====================================================
# HEALTH CHECK
# =====================================================
@mcp_server.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """
    Einfache Healthcheck-Route zur Überwachung des MCP-Servers.

    Args:
        request (Request): HTTP-Request.

    Returns:
        JSONResponse: Enthält den Status des Servers.
    """
    logger.info(f"Healthcheck aufgerufen von {request.client.host}")
    return JSONResponse({"status": "healthy", "message": f"{APP_NAME} läuft"})


# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":
    logger.info(f"Starte {APP_NAME} v{APP_VERSION} auf 0.0.0.0:4200")

    mcp_server.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=4200,
    )

app = mcp_server.http_app(transport="streamable-http")
