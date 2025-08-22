from typing import Optional
from uuid import UUID

from loguru import logger

from restapi.repositories.user_repository import UserRepository
from restapi.models.user import (
    UserCreateRequestModel,
    UserResponseModel,
    UserChangePasswordRequestModel,
    UserChangeUsernameRequestModel
)
from restapi.routes.exceptions import (
    EntityNotFoundError,
    EntityAlreadyExistsError,
    ValidationError,
    handle_repository_error
)


class UserService:
    """Kapselt die Geschäftslogik rund um Benutzer.

    Warum es diesen Service gibt:
    - Validierungen zentral halten (z. B. minimale Längen, Plausibilitäten)
    - Repository-Fehler in konsistente API-Fehler übersetzen
    - Seiteneffekte (z. B. Logging) gebündelt steuern
    """

    def __init__(self, user_repository: UserRepository):
        self.user_repo = user_repository

    def get_user_by_id(self, user_id: UUID) -> UserResponseModel | None:
        """
        Holt einen Benutzer anhand der ID und validiert dessen Existenz.

        Args:
            user_id: Eindeutige ID des Benutzers

        Returns:
            UserResponseModel: Der gefundene Benutzer

        Raises:
            EntityNotFoundError: Wenn der Benutzer nicht existiert
        """
        try:
            user = self.user_repo.get_by_id(user_id)
            if user is None:
                raise EntityNotFoundError("User", user_id)

            logger.debug(f"User {user_id} erfolgreich abgerufen")
            return UserResponseModel.from_entity(user)

        except Exception as retrieval_exception:
            # Fehler an zentrale Handler-Funktion übergeben, um konsistente API-Fehler zu erzeugen
            handle_repository_error("Abrufen", "User", retrieval_exception)

    def get_user_by_username(self, username: str) -> Optional[UserResponseModel]:
        """
        Holt einen Benutzer anhand des Benutzernamens.

        Args:
            username: Benutzername

        Returns:
            Optional[UserResponseModel]: Der gefundene Benutzer oder None
        """
        try:
            user = self.user_repo.get_by_username(username)
            if user is None:
                return None

            logger.debug(f"User '{username}' erfolgreich abgerufen")
            return UserResponseModel.from_entity(user)

        except Exception as username_retrieval_exception:
            handle_repository_error("Abrufen", "User", username_retrieval_exception)

    def create_user(self, user_data: UserCreateRequestModel) -> UserResponseModel | None:
        """
        Erstellt einen neuen Benutzer mit Validierungen (u. a. Mindestlängen).

        Args:
            user_data: Die Benutzer-Daten

        Returns:
            UserResponseModel: Der erstellte Benutzer

        Raises:
            EntityAlreadyExistsError: Wenn ein Benutzer mit dem Benutzernamen bereits existiert
            ValidationError: Bei ungültigen Eingabedaten
        """
        try:
            if not user_data.username or len(user_data.username.strip()) < 3:
                # Begründung: zu kurze Namen erschweren Eindeutigkeit/Lesbarkeit
                raise ValidationError("Benutzername muss mindestens 3 Zeichen lang sein")

            if not user_data.password or len(user_data.password) < 6:
                # Begründung: Mindestlänge als einfaches Basiskriterium für Passwortstärke
                raise ValidationError("Passwort muss mindestens 6 Zeichen lang sein")

            user_response = self.user_repo.create_user(user_data)
            if user_response is None:
                raise EntityAlreadyExistsError("User", f"Benutzername '{user_data.username}'")

            logger.info(f"User '{user_data.username}' erfolgreich erstellt")
            return user_response

        except ValidationError:
            raise
        except EntityAlreadyExistsError:
            raise
        except Exception as creation_exception:
            if "bereits vergeben" in str(creation_exception) or "already exists" in str(creation_exception):
                raise EntityAlreadyExistsError("User", f"Benutzername '{user_data.username}'")
            handle_repository_error("Erstellen", "User", creation_exception)

    def change_password(self, user_id: UUID, password_data: UserChangePasswordRequestModel) -> UserResponseModel | None:
        """
        Ändert das Passwort eines Benutzers nach Validierung.

        Args:
            user_id: ID des Benutzers
            password_data: Neue Passwort-Daten

        Returns:
            UserResponseModel: Der aktualisierte Benutzer

        Raises:
            EntityNotFoundError: Wenn der Benutzer nicht existiert
            ValidationError: Bei ungültigem alten Passwort oder schwachem neuen Passwort
        """
        try:
            if not password_data.new_password or len(password_data.new_password) < 6:
                raise ValidationError("Neues Passwort muss mindestens 6 Zeichen lang sein")

            user_response = self.user_repo.change_password(user_id, password_data)
            if user_response is None:
                raise EntityNotFoundError("User", user_id)

            logger.info(f"Passwort für User {user_id} erfolgreich geändert")
            return user_response

        except ValidationError:
            raise
        except EntityNotFoundError:
            raise
        except Exception as password_change_exception:
            if "nicht gefunden" in str(password_change_exception) or "not found" in str(password_change_exception):
                raise EntityNotFoundError("User", user_id)
            if (
                "ungültig" in str(password_change_exception)
                or "invalid" in str(password_change_exception)
                or "falsch" in str(password_change_exception)
            ):
                raise ValidationError("Aktuelles Passwort ist ungültig")
            handle_repository_error("Passwort ändern", "User", password_change_exception)

    def change_username(self, user_id: UUID, username_data: UserChangeUsernameRequestModel) -> UserResponseModel | None:
        """
        Ändert den Benutzernamen eines Benutzers.

        Args:
            user_id: ID des Benutzers
            username_data: Neue Benutzername-Daten

        Returns:
            UserResponseModel: Der aktualisierte Benutzer

        Raises:
            EntityNotFoundError: Wenn der Benutzer nicht existiert
            EntityAlreadyExistsError: Wenn der neue Benutzername bereits vergeben ist
            ValidationError: Bei ungültigem Benutzernamen-Format
        """
        try:
            # Validierung: Username-Format
            if not username_data.new_username or len(username_data.new_username.strip()) < 3:
                raise ValidationError("Neuer Benutzername muss mindestens 3 Zeichen lang sein")

            user_response = self.user_repo.change_username(user_id, username_data)
            if user_response is None:
                raise EntityNotFoundError("User", user_id)

            logger.info(f"Benutzername für User {user_id} erfolgreich zu '{username_data.new_username}' geändert")
            return user_response

        except ValidationError:
            raise
        except EntityNotFoundError:
            raise
        except Exception as username_change_exception:
            if "nicht gefunden" in str(username_change_exception) or "not found" in str(username_change_exception):
                raise EntityNotFoundError("User", user_id)
            if "bereits vergeben" in str(username_change_exception) or "already exists" in str(username_change_exception):
                raise EntityAlreadyExistsError("User", f"Benutzername '{username_data.new_username}'")
            handle_repository_error("Benutzername ändern", "User", username_change_exception)

    def delete_user(self, user_id: UUID) -> bool | None:
        """
        Löscht einen Benutzer endgültig.

        Args:
            user_id: ID des zu löschenden Benutzers

        Returns:
            bool: True, wenn erfolgreich gelöscht

        Raises:
            EntityNotFoundError: Wenn der Benutzer nicht existiert
        """
        try:
            success = self.user_repo.delete_user(user_id)
            if not success:
                raise EntityNotFoundError("User", user_id)

            logger.info(f"User {user_id} erfolgreich gelöscht")
            return True

        except EntityNotFoundError:
            raise
        except Exception as deletion_exception:
            if "nicht gefunden" in str(deletion_exception) or "not found" in str(deletion_exception):
                raise EntityNotFoundError("User", user_id)
            handle_repository_error("Löschen", "User", deletion_exception)

    def authenticate_user(self, username: str, password: str) -> Optional[UserResponseModel]:
        """
        Authentifiziert einen Benutzer per Benutzername/Passwort.

        Warum hier und nicht im Router:
        - Trennt Transport (HTTP) von Fachlogik (Auth)
        - Erleichtert Tests und Wiederverwendung

        Args:
            username: Benutzername
            password: Passwort

        Returns:
            Optional[UserResponseModel]: Der authentifizierte Benutzer oder None bei ungültigen Credentials
        """
        try:
            user = self.user_repo.authenticate_user(username, password)
            if user is None:
                logger.debug(f"Authentifizierung fehlgeschlagen für Benutzername '{username}'")
                return None

            logger.info(f"User '{username}' erfolgreich authentifiziert")
            return UserResponseModel.from_entity(user)

        except Exception as authentication_exception:
            logger.warning(f"Fehler bei Authentifizierung für '{username}': {authentication_exception}")
            return None

    def login_user(self, username: str, password: str, token_expire_minutes: int = 30) -> Optional[dict]:
        """
        Vollständiger Login-Prozess: Authentifizierung und JWT-Erstellung.

        Args:
            username: Benutzername
            password: Passwort
            token_expire_minutes: Token-Ablaufzeit in Minuten

        Returns:
            Optional[dict]: Login-Daten mit Token und User-Info oder None bei Fehler
        """
        try:
            user_entity = self.user_repo.authenticate_user(username, password)
            if user_entity is None:
                logger.debug(f"Login fehlgeschlagen für Benutzername '{username}'")
                return None

            from datetime import timedelta
            access_token_expires = timedelta(minutes=token_expire_minutes)
            access_token = user_entity.create_access_token(
                data={"sub": user_entity.id},
                expires_delta=access_token_expires
            )

            user_response = UserResponseModel.from_entity(user_entity)

            logger.info(f"User '{username}' erfolgreich eingeloggt")

            return {
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": token_expire_minutes * 60,
                "user": user_response
            }

        except Exception as login_exception:
            logger.error(f"Login-Fehler für '{username}': {login_exception}")
            return None

    def validate_user_access(self, user_id: UUID, resource_user_id: str) -> bool:
        """
        Validiert, ob ein Benutzer auf eine Ressource zugreifen darf.

        Begründung: Der einfache Vergleich verhindert Querzugriffe zwischen Benutzern, ohne
        bereits die Datenbank unnötig zu belasten.

        Args:
            user_id: ID des anfragenden Benutzers
            resource_user_id: Benutzer-ID der zu prüfenden Ressource

        Returns:
            bool: True, wenn Zugriff erlaubt, sonst Fehler

        Raises:
            EntityNotFoundError: Wenn der Benutzer nicht existiert
            ValidationError: Wenn Zugriff verweigert wird
        """
        if user_id != resource_user_id:
            logger.warning(f"User {user_id} versuchte Zugriff auf Ressource von User {resource_user_id}")
            raise ValidationError("Zugriff verweigert: Sie können nur auf Ihre eigenen Ressourcen zugreifen")

        user = self.user_repo.get_by_id(user_id)
        if user is None:
            raise EntityNotFoundError("User", user_id)

        return True
