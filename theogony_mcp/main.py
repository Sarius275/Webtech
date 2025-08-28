"""
Theogony MCP Server.
FastMCP-basierter Server für LLM-Tool-Aufrufe in der Theogony-Anwendung.
"""
import os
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

# Logging konfigurieren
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

# FastMCP-Server initialisieren
mcp_server = FastMCP(name=APP_NAME)

# Middleware zum Extrahieren des Tokens
async def inject_user_token(context: Context, headers: dict):
    """
    Extrahiert den JWT-Token aus dem Authorization-Header und speichert ihn im Context.
    """
    auth_header = headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        context.user_token = auth_header[7:]
    else:
        context.user_token = None

mcp_server.add_middleware(inject_user_token)
logger.info("FastMCP Server initialisiert")

# Services initialisieren
backend_service = BackendApiService()
wikipedia_service = WikipediaService()
dbpedia_service = DbpediaService()
logger.info("Backend- und Datenbankservices initialisiert")

god_tools = GodManagementTools(backend_service, wikipedia_service, dbpedia_service)
chat_tools = ChatManagementTools(backend_service, wikipedia_service, dbpedia_service)
research_tools = ResearchTools(wikipedia_service, dbpedia_service)
logger.info("MCP-Tools initialisiert")


# ==================== MCP RESOURCES ====================

@mcp_server.resource(
    "resource://theogony-info",
    name="TheogonyMCPInfo",
    description="Grundlegende Informationen über den Theogony MCP Server",
    mime_type="application/json",
    tags={"info", "theogony"}
)
async def get_theogony_info(context: Context) -> Dict[str, Any]:
    token = getattr(context, "user_token", None)
    await context.debug(f"Abruf von theogony_info, user_token: {token}")
    logger.info(f"Theogony Info abgerufen, user_token: {token}")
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
        "request_id": str(token)
    }


# ==================== GOD MANAGEMENT TOOLS ====================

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
    token = getattr(context, "user_token", None)
    logger.info(f"Tool-Aufruf: create_god_with_context -> {god_name}, user_token: {token}")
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
    token = getattr(context, "user_token", None)
    logger.info(f"Tool-Aufruf: update_god_with_context -> {god_id}, user_token: {token}")
    return await god_tools.update_god_with_context(context, token, god_id, updated_fields, research_updates)


# ==================== CHAT MANAGEMENT TOOLS ====================

@mcp_server.tool(
    name="get_chat_history",
    description="Holt die Chat-Historie für Kontext in Gott-Unterhaltungen",
    tags={"chat", "history", "context"},
)
async def get_chat_history_tool(
    context: Context,
    chat_id: str,
    message_limit: Optional[int] = 50
) -> Dict[str, Any]:
    token = getattr(context, "user_token", None)
    logger.info(f"Tool-Aufruf: get_chat_history -> {chat_id}, user_token: {token}")
    return await chat_tools.get_chat_history(context, token, chat_id, message_limit)

@mcp_server.tool(
    name="get_god_context_for_chat",
    description="Holt umfassenden Kontext über einen Gott für authentische Chat-Antworten",
    tags={"chat", "gods", "context", "research"},
)
async def get_god_context_for_chat_tool(
    context: Context,
    god_id: str,
    include_mythology_research: bool = True
) -> Dict[str, Any]:
    token = getattr(context, "user_token", None)
    logger.info(f"Tool-Aufruf: get_god_context_for_chat -> {god_id}, user_token: {token}")
    return await chat_tools.get_god_context_for_chat(context, token, god_id, include_mythology_research)


# ==================== RESEARCH TOOLS ====================

@mcp_server.tool(
    name="search_wikipedia",
    description="Sucht in Wikipedia nach Artikeln zu einem Thema",
    tags={"research", "wikipedia", "search"},
)
async def search_wikipedia_tool(
    context: Context,
    search_query: str,
    max_results: int = 10
) -> Dict[str, Any]:
    logger.info(f"Tool-Aufruf: search_wikipedia -> {search_query}, request_id: {context.request_id}")
    return await research_tools.search_wikipedia(context, search_query, max_results)

@mcp_server.tool(
    name="get_wikipedia_summary",
    description="Holt Wikipedia-Zusammenfassung für einen Artikel",
    tags={"research", "wikipedia", "summary"},
)
async def get_wikipedia_summary_tool(
    context: Context,
    article_title: str,
    sentence_count: int = 3
) -> Dict[str, Any]:
    logger.info(f"Tool-Aufruf: get_wikipedia_summary -> {article_title}, request_id: {context.request_id}")
    return await research_tools.get_wikipedia_summary(context, article_title, sentence_count)


@mcp_server.tool(
    name="research_mythology",
    description="Führt umfassende Recherche zu einer Mythologie durch (Wikipedia + DBpedia)",
    tags={"research", "mythology", "comprehensive"},
)
async def research_mythology_tool(
    context: Context,
    mythology_name: str
) -> Dict[str, Any]:
    logger.info(f"Tool-Aufruf: research_mythology -> {mythology_name}, request_id: {context.request_id}")
    return await research_tools.research_mythology(mythology_name, context)

@mcp_server.tool(
    name="research_deity",
    description="Führt spezifische Recherche zu einer Gottheit durch",
    tags={"research", "deity", "gods"},
)
async def research_deity_tool(
    context: Context,
    deity_name: str,
    mythology: str
) -> Dict[str, Any]:
    logger.info(f"Tool-Aufruf: research_deity -> {deity_name}, request_id: {context.request_id}")
    return await research_tools.research_deity(deity_name, mythology, context)

@mcp_server.tool(
    name="search_mythological_concepts",
    description="Sucht nach mythologischen Konzepten und Begriffen",
    tags={"research", "concepts", "mythology"},
)
async def search_mythological_concepts_tool(
    context: Context,
    concept: str,
    culture: Optional[str] = None
) -> Dict[str, Any]:
    logger.info(f"Tool-Aufruf: search_mythological_concepts -> {concept}, request_id: {context.request_id}")
    return await research_tools.search_mythological_concepts(context, concept, culture)

@mcp_server.tool(
    name="find_mythological_places",
    description="Findet mythologische Orte einer bestimmten Mythologie",
    tags={"research", "places", "mythology"},
)
async def find_mythological_places_tool(
    context: Context,
    mythology: str
) -> Dict[str, Any]:
    logger.info(f"Tool-Aufruf: find_mythological_places -> {mythology}, request_id: {context.request_id}")
    return await research_tools.find_mythological_places(mythology, context)


# ==================== MCP HEALTH CHECK ====================

@mcp_server.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    logger.info(f"Healthcheck aufgerufen von {request.client.host}")
    return JSONResponse({"status": "healthy", "message": f"{APP_NAME} läuft"})


# ==================== MAIN FUNCTION ====================

if __name__ == "__main__":
    logger.info(f"Starte {APP_NAME} v{APP_VERSION} auf 0.0.0.0:4200")

    mcp_server.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=4200,
    )

app = mcp_server.http_app(transport="streamable-http")