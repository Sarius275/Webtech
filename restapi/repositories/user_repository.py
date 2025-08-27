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
from restapi.models.user.user import User
from restapi.repositories.base import Repository
from restapi.repositories.database_connector import DatabaseConnector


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
    def get_by_id(self, user_id: UUID, session: Session) -> Optional[User]:
        """
        Holt einen Benutzer anhand der ID.

        Args:
            user_id: Eindeutige ID des Benutzers

        Returns:
            Optional[User]: Gefundener Benutzer oder None
        """
        return session.query(User).filter(User.id == str(user_id)).first()

    @Repository.with_session(error_message="Fehler beim Abrufen eines Benutzers anhand des Benutzernamens!")
    def get_by_username(self, username: str, session: Session) -> Optional[User]:
        """
        Holt einen Benutzer anhand des Benutzernamens.

        Args:
            username: Benutzername

        Returns:
            Optional[User]: Gefundener Benutzer oder None
        """
        return session.query(User).filter(User.username == username).first()

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Benutzers!")
    def create_user(self, request_model: UserCreateRequestModel, session: Session) -> Optional[UserResponseModel]:
        """
        Erstellt einen neuen Benutzer.

        Args:
            request_model: Daten für den neuen Benutzer

        Returns:
            Optional[UserResponseModel]: Der erstellte Benutzer als ResponseModel, sonst None (z. B. Username belegt)
        """
        logger.info(f"Erstelle Benutzer mit Benutzername '{request_model.username}'")

        # Uniqueness-Check
        if session.query(User).filter(User.username == request_model.username).first():
            logger.warning(f"Benutzername '{request_model.username}' ist bereits vergeben")
            return None

        # Hashing erfolgt durch before_update-Event am User-Model
        user = User(username=request_model.username, password=request_model.password)
        session.add(user)
        session.commit()
        session.refresh(user)

        logger.info(f"Benutzer '{request_model.username}' erfolgreich erstellt mit ID {user.id}")
        return UserResponseModel.from_entity(user)

    @Repository.with_session(error_message="Fehler beim Ändern des Passworts!")
    def change_password(
        self,
        user_id: UUID,
        request_model: UserChangePasswordRequestModel,
        session: Session
    ) -> Optional[UserResponseModel]:
        """
        Ändert das Passwort eines Benutzers.

        Args:
            user_id: ID des Benutzers
            request_model: Neue Passwort-Daten (enthält old_password, new_password)

        Returns:
            Optional[UserResponseModel]: Aktualisierter Benutzer als ResponseModel oder None (z. B. User nicht gefunden/ungültiges altes Passwort)
        """
        logger.info(f"Passwortänderungsanfrage für Benutzer-ID {user_id}")

        user = session.query(User).filter(User.id == str(user_id)).first()
        if not user:
            logger.warning(f"Benutzer mit ID {user_id} nicht gefunden")
            return None

        # Altes Passwort prüfen
        if not user.verify_password(request_model.old_password):
            logger.warning(f"Altes Passwort für Benutzer-ID {user_id} ist ungültig")
            return None

        if request_model.old_password == request_model.new_password:
            logger.warning(f"Neues Passwort identisch mit altem Passwort für Benutzer-ID {user_id}")
            return None

        # Hashing erfolgt durch before_update-Event am User-Model
        user.password = request_model.new_password
        session.add(user)
        session.commit()
        session.refresh(user)

        logger.info(f"Passwort für Benutzer-ID {user_id} erfolgreich geändert")
        return UserResponseModel.from_entity(user)

    @Repository.with_session(error_message="Fehler beim Ändern des Benutzernamens!")
    def change_username(
        self,
        user_id: UUID,
        request_model: UserChangeUsernameRequestModel,
        session: Session
    ) -> Optional[UserResponseModel]:
        """
        Ändert den Benutzernamen eines Benutzers.

        Args:
            user_id: ID des Benutzers
            request_model: Neue Benutzernamen-Daten (enthält new_username)

        Returns:
            Optional[UserResponseModel]: Aktualisierter Benutzer als ResponseModel oder None (z. B. User nicht gefunden/Name belegt)
        """
        logger.info(f"Benutzernamensänderungsanfrage für Benutzer-ID {user_id}")

        user = session.query(User).filter(User.id == str(user_id)).first()
        if not user:
            logger.warning(f"Benutzer mit ID {user_id} nicht gefunden")
            return None

        if session.query(User).filter(User.username == request_model.new_username).first():
            logger.warning(f"Benutzername '{request_model.new_username}' ist bereits vergeben")
            return None

        user.username = request_model.new_username
        session.add(user)
        session.commit()
        session.refresh(user)

        logger.info(
            f"Benutzername für Benutzer-ID {user_id} erfolgreich geändert zu '{request_model.new_username}'"
        )
        return UserResponseModel.from_entity(user)

    @Repository.with_session(error_message="Fehler beim Löschen eines Benutzers!", exception_return_value=False)
    def delete_user(self, user_id: UUID, session: Session) -> bool:
        """
        Löscht einen Benutzer endgültig.

        Args:
            user_id: ID des zu löschenden Benutzers

        Returns:
            bool: True, wenn erfolgreich gelöscht, sonst False
        """
        user = session.query(User).filter(User.id == str(user_id)).first()
        if not user:
            logger.warning(f"Benutzer mit ID {user_id} nicht gefunden")
            return False

        session.delete(user)
        session.commit()
        logger.info(f"Benutzer '{user.username}' erfolgreich gelöscht")
        return True

    @Repository.with_session(error_message="Fehler bei der Benutzerauthentifizierung!")
    def authenticate_user(self, username: str, password: str, session: Session) -> Optional[User]:
        """
        Authentifiziert einen Benutzer per Benutzername/Passwort.

        Args:
            username: Benutzername
            password: Klartextpasswort

        Returns:
            Optional[User]: User-Entity bei Erfolg (für Token-Erstellung im Service), sonst None
        """
        user = session.query(User).filter(User.username == username).first()
        if not user:
            logger.debug(f"Authentifizierung fehlgeschlagen: Benutzer '{username}' nicht gefunden")
            return None

        if not user.verify_password(password):
            logger.debug(f"Authentifizierung fehlgeschlagen: Passwort ungültig für '{username}'")
            return None

        logger.info(f"User '{username}' erfolgreich authentifiziert")
        return user
