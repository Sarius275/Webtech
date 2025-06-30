from typing import TypeVar, Generic, List, Optional
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


class ApiResponse(BaseModel, Generic[T]):
    """Standardisierte API-Response-Struktur."""
    success: bool
    data: Optional[T] = None
    message: Optional[str] = None
    count: Optional[int] = None


def success_response(data: T, message: str = None) -> T:
    """
    Erstellt eine erfolgreiche Response.

    Args:
        data: Die zurückzugebenden Daten
        message: Optional - Erfolgsmeldung

    Returns:
        Die Daten direkt (FastAPI serialisiert automatisch)
    """
    if message:
        logger.info(message)
    return data


def list_response(items: List[T], message: str = None) -> List[T]:
    """
    Erstellt eine Response für Listen.

    Args:
        items: Liste der Elemente
        message: Optional - Info-Meldung mit Anzahl

    Returns:
        Die Liste direkt
    """
    count = len(items)
    if message:
        logger.info(f"{message} - {count} Elemente")
    else:
        logger.info(f"{count} Elemente zurückgegeben")
    return items


def created_response(data: T, entity_type: str, identifier: str = None) -> T:
    """
    Erstellt eine Response für neu erstellte Entitäten.

    Args:
        data: Die erstellte Entität
        entity_type: Typ der Entität (z.B. "Gott", "Chat")
        identifier: Optional - Name oder ID für Logging

    Returns:
        Die erstellte Entität
    """
    message = f"{entity_type} erfolgreich erstellt"
    if identifier:
        message += f": {identifier}"
    logger.info(message)
    return data
