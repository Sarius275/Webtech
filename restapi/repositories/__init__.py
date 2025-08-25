"""
Repositories Package

Dieses Package enthält alle Repository-Klassen für den Datenzugriff.
"""

from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Base, Repository
from restapi.repositories.user_repository import UserRepository
from restapi.repositories.chat_repository import ChatRepository
from restapi.repositories.god_repository import GodRepository

__all__ = [
    "Base",
    "DatabaseConnector",
    "Repository",
    "db_connector",
    "user_repo",
    "chat_repo",
    "god_repo",
]

_db_connector = None
_user_repository = None
_chat_repository = None
_god_repository = None


def db_connector() -> DatabaseConnector:
    """
    Gibt die Singleton-Instanz des DatabaseConnector zurück.

    Returns:
        DatabaseConnector: Die Singleton-Instanz des DatabaseConnector
    """
    global _db_connector
    if _db_connector is None:
        _db_connector = DatabaseConnector()
    return _db_connector


def user_repo() -> UserRepository:
    """
    Gibt die Singleton-Instanz des UserRepository zurück.

    Returns:
        UserRepository: Die Singleton-Instanz des UserRepository
    """
    global _user_repository
    if _user_repository is None:
        _user_repository = UserRepository(db_connector())
    return _user_repository

def chat_repo() -> "ChatRepository":
    """
    Gibt die Singleton-Instanz des ChatRepository zurück.

    Returns:
        ChatRepository: Die Singleton-Instanz des ChatRepository
    """
    global _chat_repository
    if _chat_repository is None:
        _chat_repository = ChatRepository(db_connector())
    return _chat_repository

def god_repo() -> "GodRepository":
    """
    Gibt die Singleton-Instanz des GodRepository zurück.

    Returns:
        GodRepository: Die Singleton-Instanz des GodRepository
    """
    global _god_repository
    if _god_repository is None:
        _god_repository = GodRepository(db_connector())
    return _god_repository