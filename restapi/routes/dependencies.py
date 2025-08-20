"""
Dependency-Funktionen für Repositories und Services.

Warum/Wofür: Kapselt Objekt-Erstellung und teilt eine DB-Verbindung,
um Wiederholungen in Routen zu vermeiden und Testbarkeit zu erhöhen.
"""

from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.user_repository import UserRepository
from restapi.repositories.god_repository import GodRepository
from restapi.repositories.chat_repository import ChatRepository
from restapi.services.user_service import UserService
from restapi.services.god_service import GodService
from restapi.services.chat_service import ChatService

# Leichtgewichtiger Connector als Singleton-ähnliche Instanz
# Warum: Vermeidet wiederholte Initialisierung in jeder Route
db_connector = DatabaseConnector()

def get_user_repository() -> UserRepository:
    """Gibt ein UserRepository zurück.

    Warum: Zentralisierte Instanziierung mit gemeinsamem DB-Connector.
    """
    return UserRepository(database=db_connector)

def get_god_repository() -> GodRepository:
    """Gibt ein GodRepository zurück.

    Warum: Zentralisierte Instanziierung mit gemeinsamen DB-Connector.
    """
    return GodRepository(database=db_connector)

def get_chat_repository() -> ChatRepository:
    """Gibt ein ChatRepository zurück.

    Warum: Zentralisierte Instanziierung mit gemeinsamen DB-Connector.
    """
    return ChatRepository(database=db_connector)

def get_user_service() -> UserService:
    """Gibt einen UserService zurück.

    Warum: Ermöglicht Routen den Zugriff auf User-spezifische Logik.
    """
    user_repo = get_user_repository()
    return UserService(user_repo)

def get_god_service() -> GodService:
    """Gibt einen GodService zurück.

    Warum: Ermöglicht Routen den Zugriff auf Gott-spezifische Logik.
    """
    god_repo = get_god_repository()
    return GodService(god_repo)

def get_chat_service() -> ChatService:
    """Gibt einen ChatService zurück.

    Warum: Ermöglicht Routen den Zugriff auf Chat-spezifische Logik.
    """
    chat_repo = get_chat_repository()
    return ChatService(chat_repo)