from fastapi import APIRouter, Depends, status
from typing import List
from uuid import UUID
from loguru import logger

from restapi.routes.auth import get_current_user
from restapi.routes.dependencies import get_god_repository
from restapi.routes.exceptions import EntityNotFoundError, EntityAlreadyExistsError, handle_repository_error
from restapi.routes.response_handlers import success_response, created_response, list_response
from restapi.services.god_service import GodService
from restapi.models.god import (
    GodCreateRequestModel,
    GodUpdateRequestModel,
    GodResponseModel
)
from restapi.models.user.user import User

router = APIRouter(prefix="/gods", tags=["Gods"])


@router.post("", response_model=GodResponseModel, status_code=status.HTTP_201_CREATED)
async def create_god(
    god_data: GodCreateRequestModel,
    current_user: User = Depends(get_current_user),
    god_repo = Depends(get_god_repository)
):
    """
    Erstellt einen neuen Gott für den angemeldeten Benutzer.

    Warum: Validierte Erstellung und konsistente Fehler bei Duplikaten/Berechtigung.
    """
    god_service = GodService(god_repo)
    try:
        god_response = god_service.create_god(god_data, current_user.id)
        return created_response(god_response, "Gott", god_data.name)
    except (EntityAlreadyExistsError, EntityNotFoundError):
        raise
    except Exception as god_creation_exception:
        handle_repository_error("Gott-Erstellung", "Gott", god_creation_exception)


@router.get("", response_model=List[GodResponseModel])
async def get_user_gods(
    current_user: User = Depends(get_current_user),
    god_repo = Depends(get_god_repository)
):
    """
    Holt alle Götter des angemeldeten Benutzers.

    Warum: Schnelle Listenansicht ohne zusätzliche Client-Filter.
    """
    god_service = GodService(god_repo)
    try:
        gods = god_service.get_user_gods(current_user.id)
        return list_response(gods, f"Götter für Benutzer {current_user.username}")
    except Exception as gods_retrieval_exception:
        handle_repository_error("Abrufen der Götter", "Götter", gods_retrieval_exception)


@router.get("/{god_id}", response_model=GodResponseModel)
async def get_god(
    god_id: UUID,
    current_user: User = Depends(get_current_user),
    god_repo = Depends(get_god_repository)
):
    """
    Holt einen spezifischen Gott des angemeldeten Benutzers.

    Warum: Ownership-Prüfung schützt vor Zugriff auf fremde Daten.
    """
    god_service = GodService(god_repo)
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
    god_repo = Depends(get_god_repository)
):
    """
    Aktualisiert einen Gott des angemeldeten Benutzers.

    Warum: Änderungen mit nachvollziehbarer Fehlerkommunikation.
    """
    god_service = GodService(god_repo)
    try:
        god_response = god_service.update_god(god_id, god_data, current_user.id)
        return success_response(god_response, f"Gott {god_response.name} aktualisiert")
    except EntityNotFoundError:
        raise
    except Exception as god_update_exception:
        handle_repository_error("Gott-Aktualisierung", "Gott", god_update_exception)


@router.delete("/{god_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_god(
    god_id: UUID,
    current_user: User = Depends(get_current_user),
    god_repo = Depends(get_god_repository)
):
    """
    Löscht einen Gott des angemeldeten Benutzers.

    Warum: Endgültige Entfernung nur für Besitzer; Logging für Nachvollziehbarkeit.
    """
    god_service = GodService(god_repo)
    try:
        god_service.delete_god(god_id, current_user.id)
        logger.info(f"Gott {god_id} für Benutzer {current_user.username} gelöscht")
    except EntityNotFoundError:
        raise
    except Exception as god_deletion_exception:
        handle_repository_error("Gott-Löschung", "Gott", god_deletion_exception)


@router.get("/mythology/{mythology}", response_model=List[GodResponseModel])
async def get_gods_by_mythology(
    mythology: str,
    current_user: User = Depends(get_current_user),
    god_repo = Depends(get_god_repository)
):
    """
    Holt alle Götter einer bestimmten Mythologie für den angemeldeten Benutzer.

    Warum: Server-seitige Filterung vermeidet unnötigen Datenverkehr.
    """
    god_service = GodService(god_repo)
    try:
        gods = god_service.get_gods_by_mythology(mythology, current_user.id)
        return list_response(gods, f"Götter der Mythologie {mythology}")
    except Exception as mythology_gods_retrieval_exception:
        handle_repository_error("Abrufen der Götter", f"Götter der Mythologie {mythology}", mythology_gods_retrieval_exception)
