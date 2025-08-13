from typing import List
import logging

from repositories.god_repository import GodRepository
from models.god import GodCreateRequestModel, GodUpdateRequestModel, GodResponseModel
from routes.exceptions import EntityNotFoundError, EntityAlreadyExistsError, handle_repository_error

logger = logging.getLogger(__name__)


class GodService:
    """Service für God-Logik und Validierung."""

    def __init__(self, god_repository: GodRepository):
        self.god_repo = god_repository

    def create_god(self, god_data: GodCreateRequestModel, user_id: str) -> GodResponseModel | None:
        """
        Erstellt einen neuen Gott mit Validierung.

        Args:
            god_data: Die Gott-Daten
            user_id: ID des Users

        Returns:
            GodResponseModel: Der erstellte Gott

        Raises:
            EntityAlreadyExistsError: Wenn ein Gott mit dem Namen bereits existiert
        """
        try:
            god_response = self.god_repo.create_god(god_data, user_id)
            if god_response is None:
                raise EntityAlreadyExistsError("Gott", f"Name '{god_data.name}'")

            logger.info(f"Gott '{god_data.name}' erfolgreich erstellt für User {user_id}")
            return god_response

        except Exception as creation_exception:
            if "bereits existiert" in str(creation_exception):
                raise EntityAlreadyExistsError("Gott", f"Name '{god_data.name}'")
            handle_repository_error("Erstellung", "Gott", creation_exception)

    def get_user_gods(self, user_id: str) -> List[GodResponseModel] | None:
        """Holt alle Götter eines Users."""
        try:
            gods = self.god_repo.get_by_user_id(user_id)
            return [GodResponseModel.convert(god) for god in gods]
        except Exception as retrieval_exception:
            handle_repository_error("Abrufen", "Götter", retrieval_exception)

    def get_god_by_id(self, god_id: str, user_id: str) -> GodResponseModel | None:
        """
        Holt einen spezifischen Gott.

        Raises:
            EntityNotFoundError: Wenn Gott nicht gefunden oder keine Berechtigung
        """
        try:
            god = self.god_repo.get_by_id(god_id)
            if not god or god.user_id != user_id:
                raise EntityNotFoundError("Gott", god_id)
            return GodResponseModel.convert(god)
        except EntityNotFoundError:
            raise
        except Exception as retrieval_exception:
            handle_repository_error("Abrufen", "Gott", retrieval_exception)

    def update_god(self, god_id: str, god_data: GodUpdateRequestModel, user_id: str) -> GodResponseModel | None:
        """Aktualisiert einen Gott."""
        try:
            god_response = self.god_repo.update_god(god_id, god_data, user_id)
            if god_response is None:
                raise EntityNotFoundError("Gott", god_id)
            return god_response
        except EntityNotFoundError:
            raise
        except Exception as update_exception:
            handle_repository_error("Aktualisierung", "Gott", update_exception)

    def delete_god(self, god_id: str, user_id: str) -> None:
        """Löscht einen Gott."""
        try:
            success = self.god_repo.delete_god(god_id, user_id)
        except EntityNotFoundError:
            raise
        except Exception as deletion_exception:
            handle_repository_error("Löschung", "Gott", deletion_exception)

    def get_gods_by_mythology(self, mythology: str, user_id: str) -> List[GodResponseModel] | None:
        """Holt Götter nach Mythologie."""
        try:
            gods = self.god_repo.get_by_mythology(mythology, user_id)
            return [GodResponseModel.convert(god) for god in gods]
        except Exception as mythology_retrieval_exception:
            handle_repository_error("Abrufen", f"Götter der Mythologie {mythology}", mythology_retrieval_exception)
