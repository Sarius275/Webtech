import os
from typing import Dict, List, Optional, Any, Annotated

import httpx
import wikipedia
from SPARQLWrapper import SPARQLWrapper, JSON
from fastapi import HTTPException
from fastmcp import FastMCP, Context
from loguru import logger
from pydantic import Field

APP_NAME = os.getenv("APP_NAME", "theogony-mcp-server")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_DESCRIPTION = """
MCP Server für Theogony - Eine Plattform zur Erstellung und Interaktion mit personalisierten mythologischen Göttern.

Dieser Server orchestriert:
- God-Chat-Funktionalität mit LLaMA 3.3 70B
- Wikipedia-Integration für mythologisches Hintergrundwissen  
- DBpedia/SPARQL für strukturierte mythologische Daten
- Direkten Datenbankzugriff für User/God/Chat-Verwaltung
- Intelligente Götter-Erstellung durch KI-gesteuerte Fragen

Der Server fungiert als Brücke zwischen dem Frontend (Streamlit) und Backend (FastAPI) und erweitert
die Anwendung um fortgeschrittene KI-Funktionalitäten für authentische mythologische Interaktionen.
"""

BACKEND_API_URL = os.getenv("BACKEND_API_URL", "http://localhost:8000")
LLAMA_API_URL = os.getenv("LLAMA_API_URL", "")
LLAMA_API_KEY = os.getenv("LLAMA_API_KEY", "")

logger.add(
    "logs/mcp.log",
    rotation="1 day",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}"
)

mcp = FastMCP(
    name=APP_NAME,
    tags={"theogony", "mythology", "ai-chat", "knowledge-integration"},
    on_duplicate_resources="warn",
    on_duplicate_tools="warn"
)

wikipedia.set_lang("de")

sparql = SPARQLWrapper("http://dbpedia.org/sparql")
sparql.setReturnFormat(JSON)


class TheogonyMCPServer:
    """Hauptklasse für den Theogony MCP Server."""

    def __init__(self):
        self.http_client = httpx.AsyncClient(timeout=30.0)
        logger.info("Theogony MCP Server initialisiert")

    async def authenticate_with_backend(self, token: str) -> Optional[Dict[str, Any]]:
        """Authentifiziert einen Benutzer mit dem Backend."""
        try:
            response = await self.http_client.get(
                f"{BACKEND_API_URL}/users/me",
                headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as authentication_exception:
            logger.error(f"Backend-Authentifizierung fehlgeschlagen: {authentication_exception}")
            return None

    async def get_user_gods(self, token: str) -> List[Dict[str, Any]]:
        """Holt alle Götter eines Benutzers vom Backend."""
        try:
            response = await self.http_client.get(
                f"{BACKEND_API_URL}/gods",
                headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as gods_retrieval_exception:
            logger.error(f"Fehler beim Abrufen der Götter: {gods_retrieval_exception}")
            return []

    async def get_chat_history(self, token: str, chat_id: str) -> List[Dict[str, Any]]:
        """Holt die Chat-Historie für einen spezifischen Chat."""
        try:
            response = await self.http_client.get(
                f"{BACKEND_API_URL}/chats/{chat_id}/messages",
                headers={"Authorization": f"Bearer {token}"}
            )
            if response.status_code == 200:
                return response.json()
            return []
        except Exception as chat_history_exception:
            logger.error(f"Fehler beim Abrufen der Chat-Historie: {chat_history_exception}")
            return []

    async def send_message_to_backend(self, token: str, chat_id: str, message: str, sender_type: str = "god") -> bool:
        """Sendet eine Nachricht an das Backend."""
        try:
            response = await self.http_client.post(
                f"{BACKEND_API_URL}/chats/{chat_id}/messages",
                headers={"Authorization": f"Bearer {token}"},
                json={"content": message}
            )
            return response.status_code == 201
        except Exception as message_sending_exception:
            logger.error(f"Fehler beim Senden der Nachricht: {message_sending_exception}")
            return False

    async def query_wikipedia(self, topic: str, sentences: int = 3) -> Optional[str]:
        """Sucht mythologische Informationen auf Wikipedia."""
        try:
            search_results = wikipedia.search(topic, results=3)
            if not search_results:
                return None

            page = wikipedia.page(search_results[0])
            summary = wikipedia.summary(search_results[0], sentences=sentences)

            logger.info(f"Wikipedia-Artikel gefunden: {page.title}")
            return f"**{page.title}**\n\n{summary}\n\nQuelle: {page.url}"

        except Exception as wikipedia_exception:
            logger.error(f"Wikipedia-Abfrage fehlgeschlagen: {wikipedia_exception}")
            return None

    async def query_dbpedia(self, entity_name: str) -> List[Dict[str, Any]]:
        """Führt eine SPARQL-Abfrage auf DBpedia für mythologische Entitäten durch."""
        try:
            query = f"""
            PREFIX dbo: <http://dbpedia.org/ontology/>
            PREFIX dbr: <http://dbpedia.org/resource/>
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            
            SELECT DISTINCT ?entity ?label ?abstract ?type ?mythology
            WHERE {{
                ?entity rdfs:label ?label .
                ?entity dbo:abstract ?abstract .
                OPTIONAL {{ ?entity rdf:type ?type }}
                OPTIONAL {{ ?entity dbo:mythology ?mythology }}
                
                FILTER (
                    CONTAINS(LCASE(?label), LCASE("{entity_name}")) ||
                    CONTAINS(LCASE(?abstract), LCASE("{entity_name}"))
                )
                FILTER (LANG(?label) = "de" || LANG(?label) = "en")
                FILTER (LANG(?abstract) = "de" || LANG(?abstract) = "en")
                FILTER (
                    CONTAINS(LCASE(?abstract), "mytholog") ||
                    CONTAINS(LCASE(?abstract), "gott") ||
                    CONTAINS(LCASE(?abstract), "god") ||
                    CONTAINS(LCASE(?abstract), "deity")
                )
            }}
            LIMIT 5
            """

            sparql.setQuery(query)
            results = sparql.query().convert()

            processed_results = []
            for result in results["results"]["bindings"]:
                processed_results.append({
                    "entity": result.get("entity", {}).get("value", ""),
                    "label": result.get("label", {}).get("value", ""),
                    "abstract": result.get("abstract", {}).get("value", "")[:500] + "...",
                    "type": result.get("type", {}).get("value", ""),
                    "mythology": result.get("mythology", {}).get("value", "")
                })

            return processed_results

        except Exception as dbpedia_exception:
            logger.error(f"DBpedia-Abfrage fehlgeschlagen: {dbpedia_exception}")
            return []

    async def generate_god_response(self, god_data: Dict[str, Any], user_message: str, context: str = "") -> str:
        """Generiert eine KI-Antwort im Charakter des Gottes."""
        try:
            system_prompt = f"""
Du bist {god_data['name']}, ein Gott aus der {god_data['mythology']} Mythologie.

Deine Eigenschaften:
- Domain: {god_data.get('domain', 'Unbekannt')}
- Persönlichkeit: {god_data.get('personality', 'Unbekannt')}
- Aussehen: {god_data.get('appearance', 'Unbekannt')}
- Kräfte: {god_data.get('powers', 'Unbekannt')}
- Hintergrundgeschichte: {god_data.get('background_story', 'Unbekannt')}

Zusätzlicher Kontext aus mythologischen Quellen:
{context}

Antworte authentisch im Charakter dieses Gottes. Verwende einen majestätischen, aber zugänglichen Ton.
Beziehe dich auf deine mythologischen Eigenschaften und dein Wissen.
Antworte auf Deutsch, es sei denn, der Benutzer verwendet eine andere Sprache.
"""

            response = await self._call_llama_api(system_prompt, user_message)

            return response or f"*{god_data['name']} schweigt nachdenklich und sammelt göttliche Weisheit...*"

        except Exception as god_response_exception:
            logger.error(f"Fehler bei der Götter-Antwort-Generierung: {god_response_exception}")
            return f"*{god_data.get('name', 'Der Gott')} ist momentan in göttlichen Angelegenheiten beschäftigt...*"

    async def _call_llama_api(self, system_prompt: str, user_message: str) -> Optional[str]:
        """Ruft die LLaMA 3.3 70B API über MyLab auf."""
        # TODO: Implementierung des MyLab API-Aufrufs
        # Placeholder für die tatsächliche API-Integration
        logger.info("LLaMA API-Aufruf (Placeholder)")
        return None

server = TheogonyMCPServer()


# =========MCP Resource Definitions=========

@mcp.resource(
    "resource://mcp-gallery-info",
    name="TheogonyMCPGalleryInfo",
    description="Stellt grundlegende Informationen über den Theogony MCP Server bereit."
)
async def get_mcp_gallery_info(ctx: Context) -> Dict[str, Any]:
    """Stellt grundlegende Informationen über den Theogony MCP Server bereit."""
    await ctx.debug(f"Abruf von mcp_gallery_info, request_id: {ctx.request_id}")
    return {
        "server_name": mcp.name,
        "server_tags": mcp.tags,
        "server_version": APP_VERSION,
        "description": APP_DESCRIPTION,
        "authors": ["Simon Bendix Elstner"],
        "contact_info": {
            "email": "simon.elstner@stud.th-luebeck.de",
        },
        "features": [
            "Intelligente Götter-Chat-Funktionalität",
            "Wikipedia-Integration für mythologisches Wissen",
            "DBpedia/SPARQL für strukturierte Daten",
            "Direkter Backend-API-Zugriff",
            "LLaMA 3.3 70B Integration über MyLab"
        ]
    }


@mcp.resource(
    "resource://user-gods/{token}",
    name="UserGodsResource",
    description="Stellt alle Götter eines authentifizierten Benutzers bereit.",
    tags={"gods", "user-data"}
)
async def get_user_gods_resource(token: str, ctx: Context) -> Dict[str, Any]:
    """Ruft alle Götter eines Benutzers ab."""
    await ctx.debug(f"Abruf von Benutzer-Göttern, request_id: {ctx.request_id}")

    user_data = await server.authenticate_with_backend(token)
    if not user_data:
        raise HTTPException(status_code=401, detail="Ungültiger Token")

    gods = await server.get_user_gods(token)

    return {
        "user": user_data,
        "gods": gods,
        "total_gods": len(gods),
        "request_id": str(ctx.request_id)
    }


@mcp.resource(
    "resource://mythology-knowledge/{topic}",
    name="MythologyKnowledgeResource",
    description="Stellt mythologisches Wissen aus Wikipedia und DBpedia bereit.",
    tags={"knowledge", "mythology", "wikipedia", "dbpedia"}
)
async def get_mythology_knowledge_resource(topic: str, ctx: Context) -> Dict[str, Any]:
    """Sammelt mythologisches Wissen zu einem Thema."""
    await ctx.debug(f"Wissenssuche für Thema '{topic}', request_id: {ctx.request_id}")

    wikipedia_info = await server.query_wikipedia(topic)
    dbpedia_info = await server.query_dbpedia(topic)

    return {
        "topic": topic,
        "wikipedia": {
            "found": wikipedia_info is not None,
            "content": wikipedia_info
        },
        "dbpedia": {
            "found": len(dbpedia_info) > 0,
            "entities": dbpedia_info
        },
        "request_id": str(ctx.request_id)
    }


# =========MCP Tools=========

@mcp.tool(
    name="chat_with_god",
    description="Führt ein Gespräch mit einem spezifischen Gott durch, basierend auf dessen Charakteristiken und mythologischem Hintergrund.",
    tags={"chat", "god-interaction", "ai-response"},
    annotations={
        "title": "Mit Gott chatten",
        "readOnlyHint": False,
        "openWorldHint": True
    }
)
async def chat_with_god_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    god_id: Annotated[str, Field(description="ID des Gottes, mit dem gechattet werden soll")],
    user_message: Annotated[str, Field(description="Nachricht des Benutzers an den Gott")],
    chat_id: Annotated[str, Field(description="ID des Chat-Sessions")],
    ctx: Context,
    include_mythology_context: Annotated[bool, Field(default=True, description="Ob mythologischer Kontext aus Wikipedia/DBpedia hinzugefügt werden soll")] = True
) -> Dict[str, Any]:
    """Führt ein intelligentes Gespräch mit einem Gott durch."""
    try:
        await ctx.info(f"Chat-Anfrage für Gott {god_id}, request_id: {ctx.request_id}")

        user_data = await server.authenticate_with_backend(user_token)
        if not user_data:
            return {
                "error": "Ungültiger Benutzer-Token",
                "success": False,
                "request_id": str(ctx.request_id)
            }

        gods = await server.get_user_gods(user_token)
        god_data = next((god for god in gods if god["id"] == god_id), None)

        if not god_data:
            return {
                "error": f"Gott mit ID {god_id} nicht gefunden",
                "success": False,
                "request_id": str(ctx.request_id)
            }

        mythology_context = ""
        if include_mythology_context:
            wikipedia_info = await server.query_wikipedia(f"{god_data['name']} {god_data['mythology']}")
            dbpedia_info = await server.query_dbpedia(god_data['name'])

            if wikipedia_info:
                mythology_context += f"Wikipedia-Kontext:\n{wikipedia_info}\n\n"

            if dbpedia_info:
                mythology_context += "DBpedia-Kontext:\n"
                for entity in dbpedia_info[:2]:
                    mythology_context += f"- {entity['label']}: {entity['abstract']}\n"

        chat_history = await server.get_chat_history(user_token, chat_id)

        god_response = await server.generate_god_response(god_data, user_message, mythology_context)

        message_sent = await server.send_message_to_backend(user_token, chat_id, god_response, "god")

        await ctx.debug(f"Götter-Chat abgeschlossen für {god_data['name']}, request_id: {ctx.request_id}")

        return {
            "success": True,
            "god_name": god_data['name'],
            "god_response": god_response,
            "message_saved": message_sent,
            "mythology_context_used": include_mythology_context,
            "chat_id": chat_id,
            "request_id": str(ctx.request_id)
        }

    except Exception as chat_exception:
        await ctx.error(f"Fehler beim Götter-Chat: {str(chat_exception)}, request_id: {ctx.request_id}")
        return {
            "error": f"Fehler beim Götter-Chat: {str(chat_exception)}",
            "success": False,
            "request_id": str(ctx.request_id)
        }


@mcp.tool(
    name="create_god_with_ai_guidance",
    description="Führt den Benutzer durch einen KI-gesteuerten Prozess zur Erstellung eines neuen Gottes mit intelligenten Fragen.",
    tags={"god-creation", "ai-guided", "interactive"},
    annotations={
        "title": "KI-gesteuerte Götter-Erstellung",
        "readOnlyHint": False,
        "openWorldHint": True
    }
)
async def create_god_with_ai_guidance_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    mythology: Annotated[str, Field(description="Gewählte Mythologie (griechisch, nordisch, ägyptisch, etc.)")],
    user_preferences: Annotated[str, Field(description="Präferenzen und Ideen des Benutzers für den Gott")],
    ctx: Context,
    creation_step: Annotated[int, Field(default=1, description="Aktueller Schritt im Erstellungsprozess")] = 1
) -> Dict[str, Any]:
    """Führt durch einen intelligenten Götter-Erstellungsprozess."""
    try:
        await ctx.info(f"KI-gesteuerte Götter-Erstellung, Schritt {creation_step}, request_id: {ctx.request_id}")

        user_data = await server.authenticate_with_backend(user_token)
        if not user_data:
            return {
                "error": "Ungültiger Benutzer-Token",
                "success": False,
                "request_id": str(ctx.request_id)
            }

        mythology_knowledge = await server.query_wikipedia(f"{mythology} mythologie")
        dbpedia_mythology = await server.query_dbpedia(f"{mythology} mythology")

        if creation_step == 1:
            questions = [
                f"Basierend auf der {mythology} Mythologie: Welche Art von Domäne sollte dein Gott beherrschen?",
                "Soll dein Gott eher wohlwollend oder furchterregend sein?",
                "Welche Rolle sollte dein Gott in der mythologischen Welt spielen?"
            ]
            next_step = 2

        elif creation_step == 2:
            questions = [
                "Wie stellst du dir das Aussehen deines Gottes vor?",
                "Welche besonderen Kräfte sollte dein Gott besitzen?",
                "Hat dein Gott bestimmte Symbole oder heilige Tiere?"
            ]
            next_step = 3

        else:
            questions = [
                "Welche epische Geschichte führte zu deines Gottes Aufstieg?",
                "Hat dein Gott Verbündete oder Feinde unter anderen Göttern?",
                "Wie interagiert dein Gott mit Sterblichen?"
            ]
            next_step = "complete"

        return {
            "success": True,
            "mythology": mythology,
            "current_step": creation_step,
            "next_step": next_step,
            "questions": questions,
            "mythology_context": {
                "wikipedia": mythology_knowledge[:500] if mythology_knowledge else None,
                "related_entities": len(dbpedia_mythology)
            },
            "user_preferences": user_preferences,
            "ai_suggestions": f"Basierend auf deinen Präferenzen zur {mythology} Mythologie, empfehle ich dir, die folgenden Aspekte zu berücksichtigen...",
            "request_id": str(ctx.request_id)
        }

    except Exception as creation_exception:
        await ctx.error(f"Fehler bei der KI-gesteuerten Götter-Erstellung: {str(creation_exception)}, request_id: {ctx.request_id}")
        return {
            "error": f"Fehler bei der KI-gesteuerten Götter-Erstellung: {str(creation_exception)}",
            "success": False,
            "request_id": str(ctx.request_id)
        }


@mcp.tool(
    name="search_mythology_knowledge",
    description="Durchsucht Wikipedia und DBpedia nach mythologischem Wissen zu einem bestimmten Thema.",
    tags={"knowledge-search", "mythology", "research"},
    annotations={
        "title": "Mythologisches Wissen suchen",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def search_mythology_knowledge_tool(
    search_query: Annotated[str, Field(description="Suchbegriff für mythologisches Wissen")],
    include_related: Annotated[bool, Field(default=True, description="Ob verwandte Themen einbezogen werden sollen")],
    language: Annotated[str, Field(default="de", description="Sprache für die Suche (de/en)")],
    ctx: Context
) -> Dict[str, Any]:
    """Durchsucht mythologische Wissensdatenbanken."""
    try:
        await ctx.info(f"Wissenssuche für '{search_query}', request_id: {ctx.request_id}")

        wikipedia.set_lang(language)
        wikipedia_results = await server.query_wikipedia(search_query, sentences=5)

        dbpedia_results = await server.query_dbpedia(search_query)

        related_topics = []
        if include_related and wikipedia_results:
            try:
                search_results = wikipedia.search(search_query, results=5)
                related_topics = search_results[1:4]
            except Exception as related_search_exception:
                logger.warning(f"Verwandte Themen konnten nicht abgerufen werden: {related_search_exception}")

        return {
            "success": True,
            "search_query": search_query,
            "language": language,
            "wikipedia": {
                "found": wikipedia_results is not None,
                "content": wikipedia_results,
                "related_topics": related_topics
            },
            "dbpedia": {
                "found": len(dbpedia_results) > 0,
                "entities": dbpedia_results,
                "count": len(dbpedia_results)
            },
            "summary": f"Gefunden: {'Wikipedia-Artikel' if wikipedia_results else 'Kein Wikipedia-Artikel'}, {len(dbpedia_results)} DBpedia-Einträge",
            "request_id": str(ctx.request_id)
        }

    except Exception as search_exception:
        await ctx.error(f"Fehler bei der Wissenssuche: {str(search_exception)}, request_id: {ctx.request_id}")
        return {
            "error": f"Fehler bei der Wissenssuche: {str(search_exception)}",
            "success": False,
            "request_id": str(ctx.request_id)
        }


@mcp.tool(
    name="get_chat_context",
    description="Ruft den vollständigen Kontext eines Chats ab, einschließlich Götter-Informationen und Chat-Historie.",
    tags={"chat-context", "history", "god-data"},
    annotations={
        "title": "Chat-Kontext abrufen",
        "readOnlyHint": True,
        "openWorldHint": False
    }
)
async def get_chat_context_tool(
    user_token: Annotated[str, Field(description="JWT-Token des authentifizierten Benutzers")],
    chat_id: Annotated[str, Field(description="ID des Chats")],
    ctx: Context,
    include_mythology_research: Annotated[bool, Field(default=True, description="Ob mythologische Forschung einbezogen werden soll")] = True
) -> Dict[str, Any]:
    """Sammelt vollständigen Kontext für einen Chat."""
    try:
        await ctx.info(f"Chat-Kontext für Chat {chat_id}, request_id: {ctx.request_id}")

        user_data = await server.authenticate_with_backend(user_token)
        if not user_data:
            return {
                "error": "Ungültiger Benutzer-Token",
                "success": False,
                "request_id": str(ctx.request_id)
            }

        chat_messages = await server.get_chat_history(user_token, chat_id)

        try:
            response = await server.http_client.get(
                f"{BACKEND_API_URL}/chats/{chat_id}",
                headers={"Authorization": f"Bearer {user_token}"}
            )
            chat_details = response.json() if response.status_code == 200 else {}
        except Exception as chat_details_exception:
            logger.warning(f"Chat-Details konnten nicht abgerufen werden: {chat_details_exception}")
            chat_details = {}

        god_data = None
        mythology_context = ""

        if chat_details.get("god_id"):
            gods = await server.get_user_gods(user_token)
            god_data = next((god for god in gods if god["id"] == chat_details["god_id"]), None)

            if god_data and include_mythology_research:
                wikipedia_info = await server.query_wikipedia(f"{god_data['name']} {god_data['mythology']}")
                if wikipedia_info:
                    mythology_context = wikipedia_info

        return {
            "success": True,
            "chat_id": chat_id,
            "chat_details": chat_details,
            "message_count": len(chat_messages),
            "recent_messages": chat_messages[-10:] if len(chat_messages) > 10 else chat_messages,
            "god_data": god_data,
            "mythology_context": mythology_context,
            "user_info": {
                "username": user_data.get("username"),
                "user_id": user_data.get("id")
            },
            "request_id": str(ctx.request_id)
        }

    except Exception as context_exception:
        await ctx.error(f"Fehler beim Abrufen des Chat-Kontexts: {str(context_exception)}, request_id: {ctx.request_id}")
        return {
            "error": f"Fehler beim Abrufen des Chat-Kontexts: {str(context_exception)}",
            "success": False,
            "request_id": str(ctx.request_id)
        }
