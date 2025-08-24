from sqlalchemy.orm import Session
from typing import Optional, List
from uuid import UUID
from loguru import logger

from restapi.models.god import (
    GodCreateRequestModel,
    GodUpdateRequestModel,
    GodResponseModel
)
from restapi.models.god.god import God
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class GodRepository(Repository):
    """Repository zur Verwaltung von Göttern in der Datenbank."""

    _instance = None

    def __new__(cls, database: DatabaseConnector):
        """Stellt sicher, dass nur eine Instanz des GodRepository existiert."""
        if cls._instance is None:
            cls._instance = super(GodRepository, cls).__new__(cls)
            cls._instance.__init__(database=database)
        return cls._instance

    def __init__(self, database: DatabaseConnector):
        """Initialisiert das Repository mit der Datenbankverbindung."""
        super().__init__(database)

    @Repository.with_session(
        error_message="Fehler beim Abrufen eines Gottes anhand der ID!"
    )
    def get_by_id(self, god_id: UUID, session: Session) -> Optional[God]:
        """
        Holt einen Gott anhand seiner ID.

        :param god_id: Die UUID des Gottes
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Der gefundene Gott oder None
        """
        return session.query(God).filter(God.id == god_id).first()

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Göttern eines Benutzers!"
    )
    def get_by_user_id(self, user_id: UUID, session: Session) -> List[God]:
        """
        Holt alle Götter eines Benutzers.

        :param user_id: Die UUID des Benutzers
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Liste aller Götter des Benutzers
        """
        return session.query(God).filter(God.user_id == user_id).all()

    @Repository.with_session(
        error_message="Fehler beim Abrufen eines Gottes anhand des Namens!"
    )
    def get_by_name_and_user(self, name: str, user_id: UUID, session: Session) -> Optional[God]:
        """
        Holt einen Gott anhand seines Namens und Benutzers.

        :param name: Der Name des Gottes
        :param user_id: Die UUID des Benutzers
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Der gefundene Gott oder None
        """
        return session.query(God).filter(
            God.name == name,
            God.user_id == user_id
        ).first()

    @Repository.with_session(
        error_message="Fehler beim Erstellen eines neuen Gottes!"
    )
    def create_god(
        self, request_model: GodCreateRequestModel, user_id: UUID, session: Session
    ) -> Optional[GodResponseModel]:
        """
        Erstellt einen neuen Gott.

        :param request_model: Die Daten für den Gott
        :param user_id: Die UUID des Benutzers, der den Gott erstellt
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Der erstellte Gott als Response-Model oder None bei Fehler
        """
        logger.info(f"Erstelle Gott '{request_model.name}' für Benutzer {user_id}")

        existing_god = session.query(God).filter(
            God.name == request_model.name,
            God.user_id == user_id
        ).first()

        if existing_god:
            logger.warning(f"Gott mit Name '{request_model.name}' existiert bereits für Benutzer {user_id}")
            return None

        god = God(
            name=request_model.name,
            mythology=request_model.mythology,
            domain=request_model.domain,
            description=request_model.description,
            personality=request_model.personality,
            appearance=request_model.appearance,
            powers=request_model.powers,
            background_story=request_model.background_story,
            user_id=user_id
        )

        session.add(god)
        session.commit()
        session.refresh(god)

        logger.info(f"Gott '{request_model.name}' erfolgreich erstellt mit ID {god.id}")
        return GodResponseModel.convert(god)

    @Repository.with_session(
        error_message="Fehler beim Aktualisieren eines Gottes!"
    )
    def update_god(
        self, god_id: UUID, request_model: GodUpdateRequestModel, user_id: UUID, session: Session
    ) -> Optional[GodResponseModel]:
        """
        Aktualisiert einen bestehenden Gott.

        :param god_id: Die UUID des zu aktualisierenden Gottes
        :param request_model: Die neuen Daten für den Gott
        :param user_id: Die UUID des Benutzers (für Berechtigung)
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Der aktualisierte Gott oder None bei Fehler
        """
        logger.info(f"Aktualisiere Gott mit ID {god_id} für Benutzer {user_id}")

        god = session.query(God).filter(
            God.id == god_id,
            God.user_id == user_id
        ).first()

        if not god:
            logger.warning(f"Gott mit ID {god_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return None

        update_data = request_model.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(god, field, value)

        session.commit()
        session.refresh(god)

        logger.info(f"Gott '{god.name}' erfolgreich aktualisiert")
        return GodResponseModel.convert(god)

    @Repository.with_session(
        error_message="Fehler beim Löschen eines Gottes!",
        exception_return_value=False
    )
    def delete_god(self, god_id: UUID, user_id: UUID, session: Session) -> bool:
        """
        Löscht einen Gott.

        :param god_id: Die UUID des zu löschenden Gottes
        :param user_id: Die UUID des Benutzers (für Berechtigung)
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: True, wenn der Gott erfolgreich gelöscht wurde, sonst False
        """
        logger.info(f"Lösche Gott mit ID {god_id} für Benutzer {user_id}")

        god = session.query(God).filter(
            God.id == god_id,
            God.user_id == user_id
        ).first()

        if not god:
            logger.warning(f"Gott mit ID {god_id} nicht gefunden oder gehört nicht zu Benutzer {user_id}")
            return False

        god_name = god.name
        session.delete(god)
        session.commit()

        logger.info(f"Gott '{god_name}' erfolgreich gelöscht")
        return True

    @Repository.with_session(
        error_message="Fehler beim Abrufen von Göttern nach Mythologie!"
    )
    def get_by_mythology(self, mythology: str, user_id: UUID, session: Session) -> List[God]:
        """
        Holt alle Götter einer bestimmten Mythologie für einen Benutzer.

        :param mythology: Die Mythologie (griechisch, nordisch, etc.)
        :param user_id: Die UUID des Benutzers
        :param session: Die Datenbanksitzung (vom Decorator bereitgestellt)
        :return: Liste der Götter der angegebenen Mythologie
        """
        return session.query(God).filter(
            God.mythology == mythology,
            God.user_id == user_id
        ).all()

