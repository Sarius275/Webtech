from datetime import timedelta
from typing import Optional, Dict
from uuid import UUID

from loguru import logger

from restapi.repositories import user_repo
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

    def __init__(self):
        self.user_repo = user_repo()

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
            return UserResponseModel.convert(user)

        except Exception as retrieval_exception:
            handle_repository_error("Abrufen", "User", retrieval_exception)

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
                raise ValidationError("Benutzername muss mindestens 3 Zeichen lang sein")

            if not user_data.password or len(user_data.password) < 6:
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
            handle_repository_error("Löschen", "User", deletion_exception)


    def login_user(self, username: str, password: str, token_expire_minutes: int = 30) -> Optional[Dict]:
        """
        Vollständiger Login-Prozess: Authentifizierung + JWT-Erstellung.

        Returns:
            Dict mit UserResponseModel + Token-Daten oder None bei Fehler
        """
        user_entity = self.user_repo.authenticate_user(username, password)
        if not user_entity:
            logger.debug(f"Login fehlgeschlagen für Benutzername '{username}'")
            return None

        try:
            access_token_expires = timedelta(minutes=token_expire_minutes)
            access_token = user_entity.create_access_token(
                data={"sub": str(user_entity.id)},
                expires_delta=access_token_expires
            )

            user_model = UserResponseModel.convert(user_entity)

            logger.info(f"User '{username}' erfolgreich eingeloggt")

            return {
                "user": user_model,
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": token_expire_minutes * 60
            }

        except Exception as login_exception:
            logger.error(f"Login-Fehler für '{username}': {login_exception}")
            return None