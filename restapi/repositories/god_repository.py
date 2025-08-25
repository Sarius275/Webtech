from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID
from loguru import logger
from sqlalchemy import func

from restapi.models.god import GodCreateRequestModel, GodUpdateRequestModel, GodResponseModel
from restapi.models.god.god import God
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class GodRepository(Repository):
    """Repository zur Verwaltung von Göttern in der Datenbank."""

    _instance = None

    def __new__(cls, database: DatabaseConnector):
        """Singleton-Instanz für GodRepository."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._database = database
        return cls._instance

    @Repository.with_session(error_message="Fehler beim Abrufen eines Gottes anhand der ID!")
    def get_by_id(self, god_id: UUID, session: Session) -> Optional[GodResponseModel]:
        """
        Holt einen Gott anhand seiner ID.

        Args:
            god_id (UUID): Die UUID des Gottes
            session (Session): Die Datenbanksitzung

        Returns:
            Optional[GodResponseModel]: Der gefundene Gott oder None
        """
        god = session.query(God).filter(God.id == str(god_id)).first()
        return GodResponseModel.convert(god) if god else None

    @Repository.with_session(error_message="Fehler beim Abrufen von Göttern eines Benutzers!")
    def get_by_user_id(self, user_id: UUID, session: Session) -> List[GodResponseModel]:
        """
        Holt alle Götter eines Benutzers.

        Args:
            user_id (UUID): Die UUID des Benutzers
            session (Session): Die Datenbanksitzung

        Returns:
            List[GodResponseModel]: Liste aller Götter des Benutzers
        """
        gods = session.query(God).filter(God.user_id == str(user_id)).all()
        return [GodResponseModel.convert(god) for god in gods]

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Gottes!")
    def create_god(self, request_model: GodCreateRequestModel, user_id: UUID, session: Session) -> Optional[GodResponseModel]:
        """
        Erstellt einen neuen Gott.

        Args:
            request_model (GodCreateRequestModel): Die Daten für den neuen Gott
            user_id (UUID): Die UUID des Benutzers, der den Gott erstellt
            session (Session): Die Datenbanksitzung

        Returns:
            Optional[GodResponseModel]: Der erstellte Gott oder None bei Fehler
        """
        logger.info(f"Erstelle Gott '{request_model.name}' für Benutzer {user_id}")

        existing_god = session.query(God).filter(
            God.name == request_model.name,
            God.user_id == str(user_id)
        ).first()
        if existing_god:
            logger.warning(f"Gott mit Name '{request_model.name}' existiert bereits für Benutzer {user_id}")
            return None

        god = God(**request_model.model_dump(), user_id=user_id)
        session.add(god)
        session.commit()
        session.refresh(god)

        logger.info(f"Gott '{request_model.name}' erfolgreich erstellt mit ID {god.id}")
        return GodResponseModel.convert(god)

    @Repository.with_session(error_message="Fehler beim Aktualisieren eines Gottes!")
    def update_god(self, god_id: UUID, request_model: GodUpdateRequestModel, user_id: UUID, session: Session) -> Optional[GodResponseModel]:
        """
        Aktualisiert einen bestehenden Gott.

        Args:
            god_id (UUID): Die UUID des zu aktualisierenden Gottes
            request_model (GodUpdateRequestModel): Neue Daten des Gottes
            user_id (UUID): Die UUID des Benutzers (für Berechtigung)
            session (Session): Die Datenbanksitzung

        Returns:
            Optional[GodResponseModel]: Der aktualisierte Gott oder None bei Fehler
        """
        logger.info(f"Aktualisiere Gott mit ID {god_id} für Benutzer {user_id}")
        god = session.query(God).filter(God.id == str(god_id), God.user_id == str(user_id)).first()
        if not god:
            logger.warning(f"Gott mit ID {god_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return None

        for field, value in request_model.model_dump(exclude_unset=True).items():
            setattr(god, field, value)

        god.updated_at = func.now()
        session.commit()
        session.refresh(god)

        logger.info(f"Gott '{god.name}' erfolgreich aktualisiert")
        return GodResponseModel.convert(god)

    @Repository.with_session(error_message="Fehler beim Löschen eines Gottes!", exception_return_value=False)
    def delete_god(self, god_id: UUID, user_id: UUID, session: Session) -> bool:
        """
        Löscht einen Gott.

        Args:
            god_id (UUID): Die UUID des zu löschenden Gottes
            user_id (UUID): Die UUID des Benutzers (für Berechtigung)
            session (Session): Die Datenbanksitzung

        Returns:
            bool: True, wenn erfolgreich gelöscht, sonst False
        """
        logger.info(f"Lösche Gott mit ID {god_id} für Benutzer {user_id}")
        god = session.query(God).filter(God.id == str(god_id), God.user_id == str(user_id)).first()
        if not god:
            logger.warning(f"Gott mit ID {god_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return False

        god_name = god.name
        session.delete(god)
        session.commit()

        logger.info(f"Gott '{god_name}' erfolgreich gelöscht")
        return True
