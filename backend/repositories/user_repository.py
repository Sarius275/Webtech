"""
Repository für Benutzer-Operationen.
"""
from sqlalchemy.orm import Session
from typing import Optional, List
from loguru import logger

from backend.models.user import (
    UserCreateRequestModel,
    UserChangePasswordRequestModel,
    UserChangeUsernameRequestModel,
    UserResponseModel
)
from backend.models import User
from backend.models.user.user import verify_password
from backend.repositories.database_connector import DatabaseConnector
from backend.repositories.base import Repository


class UserRepository(Repository):
    """Repository zur Verwaltung von Benutzern in der Datenbank."""

    _instance = None

    def __new__(cls, database: DatabaseConnector):
        """Stellt sicher, dass nur eine Instanz des UserRepository existiert."""
        if cls._instance is None:
            cls._instance = super(UserRepository, cls).__new__(cls)
            cls._instance.__init__(database=database)
        return cls._instance

    def __init__(self, database: DatabaseConnector):
        """Initialisiert das Repository mit der Datenbankverbindung."""
        super().__init__(database)

    @Repository.with_session(
        error_message="Fehler beim Abrufen eines Benutzers anhand der ID!"
    )
    def get_by_id(self, user_id: str, session: Session) -> Optional[User]:
        """
        Holt einen Benutzer anhand seiner ID.

        Args:
            user_id: Die UUID des Benutzers
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[User]: Der gefundene Benutzer oder None
        """
        return session.query(User).filter(User.id == user_id).first()

    @Repository.with_session(
        error_message="Fehler beim Abrufen eines Benutzers anhand des Benutzernamens!"
    )
    def get_by_username(self, username: str, session: Session) -> Optional[User]:
        """
        Holt einen Benutzer anhand seines Benutzernamens.

        Args:
            username: Der Benutzername
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[User]: Der gefundene Benutzer oder None
        """
        return session.query(User).filter(User.username == username).first()

    @Repository.with_session(
        error_message="Fehler beim Abrufen aller Benutzer!"
    )
    def get_all(self, session: Session) -> List[User]:
        """
        Holt alle Benutzer aus der Datenbank.

        Args:
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            List[User]: Liste aller Benutzer
        """
        return session.query(User).all()

    @Repository.with_session(
        error_message="Fehler beim Erstellen eines neuen Benutzers!"
    )
    def create_user(
        self, request_model: UserCreateRequestModel, session: Session
    ) -> Optional[UserResponseModel]:
        """
        Erstellt einen neuen Benutzer.

        Args:
            request_model: Die Daten für den Benutzer
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[UserResponseModel]: Der erstellte Benutzer als Response-Model oder None bei Fehler
        """
        logger.info(f"Erstelle Benutzer mit Benutzername {request_model.username}")

        existing_user = session.query(User).filter(User.username == request_model.username).first()
        if existing_user:
            logger.warning(f"Benutzername {request_model.username} ist bereits vergeben")
            return None

        # Benutzer erstellen (password wird durch Event-Listener automatisch gehasht)
        user = User(
            username=request_model.username,
            password=request_model.password
        )

        session.add(user)
        session.commit()
        session.refresh(user)

        logger.info(f"Benutzer {request_model.username} erfolgreich erstellt mit ID {user.id}")

        return UserResponseModel.convert(user)

    @Repository.with_session(
        error_message="Fehler beim Löschen eines Benutzers!",
        exception_return_value=False
    )
    def delete_user(
        self, user_id: str, session: Session
    ) -> bool:
        """
        Löscht einen Benutzer.

        Args:
            user_id: Die UUID des zu löschenden Benutzers
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            bool: True, wenn der Benutzer erfolgreich gelöscht wurde, sonst False
        """
        logger.info(f"Lösche Benutzer mit ID {user_id}")

        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            logger.warning(f"Benutzer mit ID {user_id} nicht gefunden")
            return False

        session.delete(user)
        session.commit()

        logger.info(f"Benutzer mit ID {user_id} erfolgreich gelöscht")
        return True

    @Repository.with_session(
        error_message="Fehler bei der Benutzerauthentifizierung"
    )
    def authenticate_user(
        self, username: str, password: str, session: Session
    ) -> Optional[User]:
        """
        Authentifiziert einen Benutzer.

        Args:
            username: Der Benutzername
            password: Das eingegebene Passwort
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            Optional[User]: Der authentifizierte Benutzer oder None bei ungültigen Anmeldedaten
        """
        logger.info(f"Authentifizierungsversuch für Benutzer {username}")

        user = session.query(User).filter(User.username == username).first()

        if not user:
            logger.warning(f"Benutzer {username} nicht gefunden")
            return None

        if not verify_password(password, user.password):
            logger.warning(f"Ungültiges Passwort für Benutzer {username}")
            return None

        logger.info(f"Authentifizierung für Benutzer {username} erfolgreich")
        return user

    @Repository.with_session(
        error_message="Fehler beim Ändern des Passworts",
        exception_return_value=False
    )
    def change_password(
        self, request_model: UserChangePasswordRequestModel, session: Session
    ) -> bool:
        """
        Ändert das Passwort eines Benutzers.

        Args:
            request_model: Die Daten für die Passwortänderung
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            bool: True, wenn das Passwort erfolgreich geändert wurde, sonst False
        """
        logger.info(f"Passwortänderungsanfrage für Benutzer mit ID {request_model.user_id}")

        user = session.query(User).filter(User.id == request_model.user_id).first()
        if not user:
            logger.warning(f"Benutzer mit ID {request_model.user_id} nicht gefunden")
            return False

        # Überprüfen des alten Passworts
        if not verify_password(request_model.old_password, user.password):
            logger.warning(f"Altes Passwort für Benutzer mit ID {request_model.user_id} ist ungültig")
            return False

        # Überprüfen, ob das neue Passwort identisch mit dem alten ist
        if request_model.old_password == request_model.new_password:
            logger.warning(f"Neues Passwort ist identisch mit dem alten Passwort für Benutzer mit ID {request_model.user_id}")
            return False

        # Setzen des neuen Passworts (wird durch Event-Listener automatisch gehasht)
        user.password = request_model.new_password

        session.add(user)
        session.commit()

        logger.info(f"Passwort für Benutzer mit ID {request_model.user_id} erfolgreich geändert")
        return True

    @Repository.with_session(
        error_message="Fehler beim Ändern des Benutzernamens",
        exception_return_value=False
    )
    def change_username(
        self, request_model: UserChangeUsernameRequestModel, session: Session
    ) -> bool:
        """
        Ändert den Benutzernamen.

        Args:
            request_model: Die Daten für die Benutzernamensänderung
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            bool: True, wenn der Benutzername erfolgreich geändert wurde, sonst False
        """
        logger.info(f"Benutzernamensänderungsanfrage für Benutzer mit ID {request_model.user_id}")

        user = session.query(User).filter(User.id == request_model.user_id).first()
        if not user:
            logger.warning(f"Benutzer mit ID {request_model.user_id} nicht gefunden")
            return False

        # Prüfe, ob der neue Benutzername bereits vergeben ist
        existing_user = session.query(User).filter(User.username == request_model.new_username).first()
        if existing_user and existing_user.id != request_model.user_id:
            logger.warning(f"Benutzername {request_model.new_username} ist bereits vergeben")
            return False

        user.username = request_model.new_username

        session.add(user)
        session.commit()

        logger.info(f"Benutzername für Benutzer mit ID {request_model.user_id} erfolgreich geändert zu {request_model.new_username}")
        return True

    @Repository.with_session(
        error_message="Fehler beim Deaktivieren eines Benutzers",
        exception_return_value=False
    )
    def deactivate_user(self, user_id: str, session: Session) -> bool:
        """
        Deaktiviert einen Benutzer.

        Args:
            user_id: Die UUID des Benutzers
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            bool: True, wenn der Benutzer erfolgreich deaktiviert wurde, sonst False
        """
        logger.info(f"Deaktivierungsanfrage für Benutzer mit ID {user_id}")

        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            logger.warning(f"Benutzer mit ID {user_id} nicht gefunden")
            return False

        user.is_active = False

        session.add(user)
        session.commit()

        logger.info(f"Benutzer mit ID {user_id} erfolgreich deaktiviert")
        return True

    @Repository.with_session(
        error_message="Fehler bei der Überprüfung des Benutzernamens",
        exception_return_value=True
    )
    def is_username_taken(self, username: str, session: Session) -> bool:
        """
        Überprüft, ob ein Benutzername bereits vergeben ist.

        Args:
            username: Der zu überprüfende Benutzername
            session: Die Datenbanksitzung (vom Decorator bereitgestellt)

        Returns:
            bool: True, wenn der Benutzername bereits vergeben ist, sonst False
        """
        return session.query(User).filter(User.username == username).first() is not None
