from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID
from loguru import logger

from restapi.models.user import (
    UserCreateRequestModel,
    UserChangePasswordRequestModel,
    UserChangeUsernameRequestModel,
    UserResponseModel
)
from restapi.models import User
from restapi.models.user.user import verify_password
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class UserRepository(Repository):
    """Repository zur Verwaltung von Benutzern in der Datenbank."""

    _instance = None

    def __new__(cls, database: DatabaseConnector):
        """Singleton-Instanz für UserRepository."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._database = database
        return cls._instance

    @Repository.with_session(error_message="Fehler beim Abrufen eines Benutzers anhand der ID!")
    def get_by_id(self, user_id: UUID, session: Session) -> Optional[UserResponseModel]:
        """
        Holt einen Benutzer anhand seiner UUID.

        Args:
            user_id (UUID): UUID des Benutzers
            session (Session): Datenbanksitzung

        Returns:
            Optional[UserResponseModel]: Gefundener Benutzer oder None
        """
        user = session.query(User).filter(User.id == str(user_id)).first()
        return UserResponseModel.convert(user) if user else None

    @Repository.with_session(error_message="Fehler beim Abrufen eines Benutzers anhand des Benutzernamens!")
    def get_by_username(self, username: str, session: Session) -> Optional[UserResponseModel]:
        """
        Holt einen Benutzer anhand seines Benutzernamens.

        Args:
            username (str): Benutzername
            session (Session): Datenbanksitzung

        Returns:
            Optional[UserResponseModel]: Gefundener Benutzer oder None
        """
        user = session.query(User).filter(User.username == username).first()
        return UserResponseModel.convert(user) if user else None

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Benutzers!")
    def create_user(self, request_model: UserCreateRequestModel, session: Session) -> Optional[UserResponseModel]:
        """
        Erstellt einen neuen Benutzer.

        Args:
            request_model (UserCreateRequestModel): Daten für den neuen Benutzer
            session (Session): Datenbanksitzung

        Returns:
            Optional[UserResponseModel]: Erstellter Benutzer oder None bei Fehler
        """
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
        """
        Ändert das Passwort eines Benutzers.

        Args:
            request_model (UserChangePasswordRequestModel): Alte und neue Passwörter sowie User-ID
            session (Session): Datenbanksitzung

        Returns:
            bool: True bei erfolgreicher Änderung, sonst False
        """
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
        """
        Ändert den Benutzernamen eines Benutzers.

        Args:
            request_model (UserChangeUsernameRequestModel): Neue Username-Daten und User-ID
            session (Session): Datenbanksitzung

        Returns:
            bool: True bei erfolgreicher Änderung, sonst False
        """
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
