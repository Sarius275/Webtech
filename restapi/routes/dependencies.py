from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.user_repository import UserRepository
from restapi.repositories.god_repository import GodRepository
from restapi.repositories.chat_repository import ChatRepository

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
