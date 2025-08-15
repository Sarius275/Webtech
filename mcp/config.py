"""
Konfiguration für den MCP Server.
"""
import os

APP_NAME = os.getenv("APP_NAME", "theogony-mcp-server")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
APP_DESCRIPTION = """
MCP Server für die Theogony-Anwendung.
Ermöglicht LLM-Tool-Aufrufe für:
- Wikipedia-Recherche für mythologische Kontexte
- DBpedia SPARQL-Abfragen für strukturierte Daten
- Chat-Verwaltung zwischen Benutzern und Göttern
- Götterverwaltung und -erstellung
"""

API_BASE_URL = os.getenv("API_BASE_URL", "http://theogony-backend-service:8000").rstrip("/")

LLM_API_URL = os.getenv("LLM_API_URL", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "logs/mcp.log")

WIKIPEDIA_LANGUAGE = os.getenv("WIKIPEDIA_LANGUAGE", "de")
WIKIPEDIA_SENTENCES = int(os.getenv("WIKIPEDIA_SENTENCES", "3"))

DBPEDIA_SPARQL_ENDPOINT = os.getenv("DBPEDIA_SPARQL_ENDPOINT", "https://dbpedia.org/sparql")
DBPEDIA_MAX_RESULTS = int(os.getenv("DBPEDIA_MAX_RESULTS", "25"))

HTTP_TIMEOUT = int(os.getenv("HTTP_TIMEOUT", "30"))
