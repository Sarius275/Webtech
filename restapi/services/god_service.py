from typing import List
from uuid import UUID

from loguru import logger

from restapi.repositories.god_repository import GodRepository
from restapi.models.god import GodCreateRequestModel, GodUpdateRequestModel, GodResponseModel
from restapi.routes.exceptions import EntityNotFoundError, EntityAlreadyExistsError, handle_repository_error


class GodService:
    """Service-Layer für Gott-Entitäten.

    Worum/Wofür:
    - Trennt Router (I/O) von Geschäftslogik (Validierung, Berechtigungen)
    - Zentralisiert Fehlerbehandlung/Mapping auf API-Fehler
    - Erleichtert Tests und Wiederverwendung
    """

    def __init__(self, god_repository: GodRepository):
        """Initialisiert den Service mit einem GodRepository.

        :param god_repository: Repository für Datenzugriffe auf Götter
        :return: None
        """
        self.god_repo = god_repository

    def create_god(self, god_data: GodCreateRequestModel, user_id: UUID) -> GodResponseModel | None:
        """
        Erstellt einen neuen Gott für den angegebenen Benutzer.

        Worum/Wofür: Validierte Erstellung und konsistente Fehlerabbildung, inkl. Duplicate-Prüfung.

        :param god_data: Beschreibung des zu erstellenden Gottes
        :param user_id: Besitzer des Gottes (Berechtigung/Ownership)
        :return: Der erstellte Gott als GodResponseModel
        :raises EntityAlreadyExistsError: Wenn bereits ein Gott mit gleichem Namen existiert
        """
        try:
            god_response = self.god_repo.create_god(god_data, user_id)
            if god_response is None:
                raise EntityAlreadyExistsError("Gott", f"Name '{god_data.name}'")

            logger.info(f"Gott '{god_data.name}' erfolgreich erstellt für User {user_id}")
            return god_response

        except Exception as creation_exception:
            # Mapping von Repo-Fehlern auf konsistente API-Fehler
            if "bereits existiert" in str(creation_exception):
                raise EntityAlreadyExistsError("Gott", f"Name '{god_data.name}'")
            handle_repository_error("Erstellung", "Gott", creation_exception)

    def get_user_gods(self, user_id: UUID) -> List[GodResponseModel] | None:
        """Holt alle Götter eines Benutzers.

        Worum/Wofür: Liefert die Übersicht für UI/Listenansichten ohne zusätzliche Logik.

        :param user_id: ID des Benutzers
        :return: Liste der Götter als GodResponseModel
        """
        try:
            gods = self.god_repo.get_by_user_id(user_id)
            return [GodResponseModel.convert(god) for god in gods]
        except Exception as retrieval_exception:
            handle_repository_error("Abrufen", "Götter", retrieval_exception)

    def get_god_by_id(self, god_id: UUID, user_id: UUID) -> GodResponseModel | None:
        """
        Holt einen spezifischen Gott und prüft Besitzrechte.

        Worum/Wofür: Schutz vor fremdem Zugriff

        :param god_id: ID des gesuchten Gottes
        :param user_id: ID des Besitzers (Ownership-Check)
        :return: Der Gott als GodResponseModel
        :raises EntityNotFoundError: Wenn Gott nicht gefunden oder keine Berechtigung
        """
        try:
            god = self.god_repo.get_by_id(god_id)
            # Ownership-Prüfung: Nutzer darf nur seine eigenen Götter sehen
            if not god or god.user_id != user_id:
                raise EntityNotFoundError("Gott", god_id)
            return GodResponseModel.convert(god)
        except EntityNotFoundError:
            raise
        except Exception as retrieval_exception:
            handle_repository_error("Abrufen", "Gott", retrieval_exception)

    def update_god(self, god_id: UUID, god_data: GodUpdateRequestModel, user_id: UUID) -> GodResponseModel | None:
        """Aktualisiert Eigenschaften eines Gottes nach Berechtigungsprüfung.

        Worum/Wofür: Änderungsoperationen mit klarer Fehlerkommunikation.

        :param god_id: ID des zu aktualisierenden Gottes
        :param god_data: Neue Daten für den Gott
        :param user_id: ID des Besitzers (Ownership-Check)
        :return: Der aktualisierte Gott als GodResponseModel
        :raises EntityNotFoundError: Wenn der Gott nicht gefunden wird oder keine Berechtigung besteht
        """
        try:
            god_response = self.god_repo.update_god(god_id, god_data, user_id)
            if god_response is None:
                raise EntityNotFoundError("Gott", god_id)
            return god_response
        except EntityNotFoundError:
            raise
        except Exception as update_exception:
            handle_repository_error("Aktualisierung", "Gott", update_exception)

    def delete_god(self, god_id: UUID, user_id: UUID) -> None:
        """Löscht einen Gott endgültig (nur vom Besitzer möglich).

        Worum/Wofür: Klares Ownership-Enforcement; kein Leck fremder Ressourcen.

        :param god_id: ID des zu löschenden Gottes
        :param user_id: ID des Besitzers (Ownership-Check)
        :return: None
        :raises EntityNotFoundError: Wenn der Gott nicht gefunden wird oder keine Berechtigung besteht
        """
        try:
            success = self.god_repo.delete_god(god_id, user_id)
            if not success:
                raise EntityNotFoundError("Gott", god_id)
        except EntityNotFoundError:
            raise
        except Exception as deletion_exception:
            handle_repository_error("Löschung", "Gott", deletion_exception)

    def get_gods_by_mythology(self, mythology: str, user_id: UUID) -> List[GodResponseModel] | None:
        """Filtert Götter eines Benutzers nach Mythologie (z. B. griechisch, nordisch).

        Worum/Wofür: UI-Filterung ohne zusätzliche Client-Logik.

        :param mythology: Name der Mythologie
        :param user_id: ID des Benutzers
        :return: Liste der passenden Götter als GodResponseModel
        """
        try:
            gods = self.god_repo.get_by_mythology(mythology, user_id)
            return [GodResponseModel.convert(god) for god in gods]
        except Exception as mythology_retrieval_exception:
            handle_repository_error("Abrufen", f"Götter der Mythologie {mythology}", mythology_retrieval_exception)
