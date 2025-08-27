from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session
from loguru import logger

from restapi.models.user import (
    UserCreateRequestModel,
    UserChangePasswordRequestModel,
    UserChangeUsernameRequestModel,
    UserResponseModel,
)
from restapi.models.user.user import User, verify_password
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class UserRepository(Repository):
    """Repository zur Verwaltung von Benutzern in der Datenbank."""

    def __init__(self, database: DatabaseConnector):
        """
        Initialisiert das Repository mit einem Datenbank-Connector.

        Args:
            database (DatabaseConnector): Datenbank-Connector
        """
        super().__init__(database)

    @Repository.with_session(error_message="Fehler beim Abrufen eines Benutzers anhand der ID!")
    def get_by_id(self, user_id: UUID, session: Session) -> Optional[UserResponseModel]:
        user = session.query(User).filter(User.id == str(user_id)).first()
        return UserResponseModel.convert(user) if user else None

    @Repository.with_session(error_message="Fehler beim Abrufen eines Benutzers anhand des Benutzernamens!")
    def get_by_username(self, username: str, session: Session) -> Optional[UserResponseModel]:
        user = session.query(User).filter(User.username == username).first()
        return UserResponseModel.convert(user) if user else None

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Benutzers!")
    def create_user(self, request_model: UserCreateRequestModel, session: Session) -> Optional[UserResponseModel]:
        logger.info(f"Erstelle Benutzer mit Benutzername '{request_model.username}'")

        existing_user = session.query(User).filter(User.username == request_model.username).first()
        if existing_user:
            logger.warning(f"Benutzername '{request_model.username}' ist bereits vergeben")
            return None

        user = User(username=request_model.username, password=request_model.password)
        session.add(user)
        session.commit()
        session.refresh(user)

        logger.info(f"Benutzer '{request_model.username}' erfolgreich erstellt mit ID {user.id}")
        return UserResponseModel.convert(user)

    @Repository.with_session(error_message="Fehler beim Ändern des Passworts", exception_return_value=False)
    def change_password(self, request_model: UserChangePasswordRequestModel, session: Session) -> bool:
        logger.info(f"Passwortänderungsanfrage für Benutzer-ID {request_model.user_id}")
        user = session.query(User).filter(User.id == str(request_model.user_id)).first()
        if not user:
            logger.warning(f"Benutzer mit ID {request_model.user_id} nicht gefunden")
            return False

        if not verify_password(request_model.old_password, user.password):
            logger.warning(f"Altes Passwort für Benutzer-ID {request_model.user_id} ist ungültig")
            return False

        if request_model.old_password == request_model.new_password:
            logger.warning(f"Neues Passwort identisch mit altem Passwort für Benutzer-ID {request_model.user_id}")
            return False

        user.password = request_model.new_password
        session.add(user)
        session.commit()
        logger.info(f"Passwort für Benutzer-ID {request_model.user_id} erfolgreich geändert")
        return True

    @Repository.with_session(error_message="Fehler beim Ändern des Benutzernamens", exception_return_value=False)
    def change_username(self, request_model: UserChangeUsernameRequestModel, session: Session) -> bool:
        logger.info(f"Benutzernamensänderungsanfrage für Benutzer-ID {request_model.user_id}")
        user = session.query(User).filter(User.id == str(request_model.user_id)).first()
        if not user:
            logger.warning(f"Benutzer mit ID {request_model.user_id} nicht gefunden")
            return False

        existing_user = session.query(User).filter(User.username == request_model.new_username).first()
        if existing_user:
            logger.warning(f"Benutzername '{request_model.new_username}' ist bereits vergeben")
            return False

        user.username = request_model.new_username
        session.add(user)
        session.commit()
        logger.info(f"Benutzername für Benutzer-ID {request_model.user_id} erfolgreich geändert zu '{request_model.new_username}'")
        return True
