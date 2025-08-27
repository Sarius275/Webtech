from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import func
from loguru import logger

from restapi.models.god import GodCreateRequestModel, GodUpdateRequestModel, GodResponseModel
from restapi.models.god.god import God
from restapi.repositories.database_connector import DatabaseConnector
from restapi.repositories.base import Repository


class GodRepository(Repository):
    """Repository zur Verwaltung von Göttern in der Datenbank."""

    def __init__(self, database: DatabaseConnector):
        """
        Initialisiert das Repository mit einem Datenbank-Connector.

        Args:
            database (DatabaseConnector): Datenbank-Connector
        """
        super().__init__(database)

    @Repository.with_session(error_message="Fehler beim Abrufen eines Gottes anhand der ID!")
    def get_by_id(self, god_id: UUID, session: Session) -> Optional[GodResponseModel]:
        god = session.query(God).filter(God.id == str(god_id)).first()
        return GodResponseModel.convert(god) if god else None

    @Repository.with_session(error_message="Fehler beim Abrufen von Göttern eines Benutzers!")
    def get_by_user_id(self, user_id: UUID, session: Session) -> List[GodResponseModel]:
        gods = session.query(God).filter(God.user_id == str(user_id)).all()
        return [GodResponseModel.convert(god) for god in gods]

    @Repository.with_session(error_message="Fehler beim Erstellen eines neuen Gottes!")
    def create_god(self, request_model: GodCreateRequestModel, user_id: UUID, session: Session) -> Optional[GodResponseModel]:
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
