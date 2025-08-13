from repositories.database_connector import DatabaseConnector
from repositories.user_repository import UserRepository
from repositories.god_repository import GodRepository
from repositories.chat_repository import ChatRepository
from services.user_service import UserService
from services.god_service import GodService

from restapi.services.chat_service import ChatService

db_connector = DatabaseConnector()

def get_user_repository() -> UserRepository:
    """Dependency für UserRepository."""
    return UserRepository(database=db_connector)

def get_god_repository() -> GodRepository:
    """Dependency für GodRepository."""
    return GodRepository(database=db_connector)

def get_chat_repository() -> ChatRepository:
    """Dependency für ChatRepository."""
    return ChatRepository(database=db_connector)

def get_user_service() -> UserService:
    """Dependency für UserService."""
    user_repo = get_user_repository()
    return UserService(user_repo)

def get_god_service() -> GodService:
    """Dependency für GodService."""
    god_repo = get_god_repository()
    return GodService(god_repo)
