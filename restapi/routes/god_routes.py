from fastapi import Depends, status
from typing import List
from uuid import UUID
from loguru import logger

from restapi.models.god import (
    GodCreateRequestModel,
    GodUpdateRequestModel,
    GodResponseModel
)
from restapi.models import User
from restapi.routes.auth import get_current_user
from restapi.routes.dependencies import get_god_service
from restapi.routes.exceptions import EntityNotFoundError, EntityAlreadyExistsError, handle_repository_error
from restapi.routes.response_handlers import success_response, created_response, list_response
from restapi.routes.versioning import get_god_router

router = get_god_router()


@router.post("", response_model=GodResponseModel, status_code=status.HTTP_201_CREATED)
async def create_god(
    god_data: GodCreateRequestModel,
    current_user: User = Depends(get_current_user),
    god_service = Depends(get_god_service)
):
    """
    Erstellt einen neuen Gott für den angemeldeten Benutzer.

    Ownership-Check wird serverseitig durchgeführt, um Duplikate zu vermeiden.

    Args:
        god_data (GodCreateRequestModel): Name, Mythologie, Domäne etc.
        current_user (User): Angemeldeter Benutzer
        god_service: Abhängigkeit zum Gott-Service

    Returns:
        GodResponseModel: Erstellter Gott
    """
    try:
        logger.info(f"Neuer Gott wird erstellt: {god_data} für Benutzer {current_user.username}")
        god_response = god_service.create_god(god_data, current_user.id)
        logger.info(f"Gott erstellt: {god_data.name} für Benutzer {current_user.username}")
        return created_response(god_response, "Gott", god_data.name)
    except (EntityAlreadyExistsError, EntityNotFoundError):
        raise
    except Exception as god_creation_exception:
        handle_repository_error("Gott-Erstellung", "Gott", god_creation_exception)


@router.get("", response_model=List[GodResponseModel])
async def get_user_gods(
    current_user: User = Depends(get_current_user),
    god_service = Depends(get_god_service)
):
    """
    Holt alle Götter des angemeldeten Benutzers.

    Returns:
        List[GodResponseModel]: Alle Götter des Benutzers
    """
    try:
        gods = god_service.get_user_gods(current_user.id)
        return list_response(gods, f"Götter für Benutzer {current_user.username}")
    except Exception as gods_retrieval_exception:
        handle_repository_error("Abrufen der Götter", "Götter", gods_retrieval_exception)


@router.get("/{god_id}", response_model=GodResponseModel)
async def get_god(
    god_id: UUID,
    current_user: User = Depends(get_current_user),
    god_service = Depends(get_god_service)
):
    """
    Holt einen spezifischen Gott des angemeldeten Benutzers.

    Args:
        god_id (UUID): ID des Gottes
        current_user (User): Angemeldeter Benutzer
        god_service: Abhängigkeit zum Gott-Service

    Returns:
        GodResponseModel: Angefragter Gott
    """
    try:
        god = god_service.get_god_by_id(god_id, current_user.id)
        return success_response(god, f"Gott {god.name} abgerufen")
    except EntityNotFoundError:
        raise
    except Exception as god_retrieval_exception:
        handle_repository_error("Abrufen des Gottes", "Gott", god_retrieval_exception)


@router.put("/{god_id}", response_model=GodResponseModel)
async def update_god(
    god_id: UUID,
    god_data: GodUpdateRequestModel,
    current_user: User = Depends(get_current_user),
    god_service = Depends(get_god_service)
):
    """
    Aktualisiert einen Gott des angemeldeten Benutzers.

    Args:
        god_id (UUID): ID des Gottes
        god_data (GodUpdateRequestModel): Zu ändernde Felder
        current_user (User): Angemeldeter Benutzer
        god_service: Abhängigkeit zum Gott-Service

    Returns:
        GodResponseModel: Aktualisierte Gott-Daten
    """
    try:
        god_response = god_service.update_god(god_id, god_data, current_user.id)
        logger.info(f"Gott aktualisiert: {god_response.name} für Benutzer {current_user.username}")
        return success_response(god_response, f"Gott {god_response.name} aktualisiert")
    except EntityNotFoundError:
        raise
    except Exception as god_update_exception:
        handle_repository_error("Gott-Aktualisierung", "Gott", god_update_exception)


@router.delete("/{god_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_god(
    god_id: UUID,
    current_user: User = Depends(get_current_user),
    god_service = Depends(get_god_service)
):
    """
    Löscht einen Gott des angemeldeten Benutzers.

    Args:
        god_id (UUID): ID des zu löschenden Gottes
        current_user (User): Angemeldeter Benutzer
        god_service: Abhängigkeit zum Gott-Service
    """
    try:
        god_service.delete_god(god_id, current_user.id)
        logger.info(f"Gott gelöscht: {god_id} für Benutzer {current_user.username}")
    except EntityNotFoundError:
        raise
    except Exception as god_deletion_exception:
        handle_repository_error("Gott-Löschung", "Gott", god_deletion_exception)
