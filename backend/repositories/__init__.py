"""
Repository-Modul für die Datenbankzugriffe.
Stellt Singleton-Instanzen für alle Repositories bereit.
"""
from backend.repositories.database_connector import DatabaseConnector
from backend.repositories.base import Base, Repository
from backend.repositories.user_repository import UserRepository

__all__ = [
    "Base",
    "DatabaseConnector",
    "Repository",
    "db_connector",
    "user_repo",
]

_db_connector = None
_user_repository = None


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
