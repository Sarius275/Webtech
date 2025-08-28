"""
Dependency-Funktionen für Repositories und Services.

Warum/Wofür: Kapselt Objekt-Erstellung und teilt eine DB-Verbindung,
um Wiederholungen in Routen zu vermeiden und Testbarkeit zu erhöhen.
"""
from fastapi import Depends
from restapi.repositories.database_connector import DatabaseConnector
from restapi.services.user_service import UserService
from restapi.services.god_service import GodService
from restapi.services.chat_service import ChatService
from restapi.services.llm_service import LlmService
from restapi.routes.auth import get_raw_token

# Leichtgewichtiger Connector als Singleton-ähnliche Instanz
# Warum: Vermeidet wiederholte Initialisierung in jeder Route
db_connector = DatabaseConnector()

def get_user_service() -> UserService:
    """Gibt einen UserService zurück.

    Warum: Ermöglicht Routen den Zugriff auf User-spezifische Logik.
    """
    return UserService()

def get_god_service() -> GodService:
    """Gibt einen GodService zurück.

    Warum: Ermöglicht Routen den Zugriff auf Gott-spezifische Logik.
    """
    return GodService()

def get_chat_service() -> ChatService:
    """Gibt einen ChatService zurück.

    Warum: Ermöglicht Routen den Zugriff auf Chat-spezifische Logik.
    """
    return ChatService()

def get_llm_service(raw_token: str = Depends(get_raw_token)) -> LlmService:
    """Gibt einen LlmService zurück.

    Warum: Ermöglicht Routen den Zugriff auf LLM-spezifische Logik.
    """
    return LlmService(user_token=raw_token)
