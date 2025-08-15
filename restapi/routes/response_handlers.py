from typing import TypeVar, Generic, List, Optional
from pydantic import BaseModel
from loguru import logger

T = TypeVar('T')


class ApiResponse(BaseModel, Generic[T]):
    """Standardisierte API-Response-Struktur.

    Wofür: Einheitliche Form für erfolgreiche und informative Antworten,
    erleichtert Frontend-Handling und Logging.
    """
    success: bool
    data: Optional[T] = None
    message: Optional[str] = None
    count: Optional[int] = None


def success_response(data: T, message: str = None) -> T:
    """
    Erstellt eine erfolgreiche Response.

    Warum: Häufige Erfolgspfade zentralisieren und optional eine Info loggen.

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

    Warum: Zählt Elemente für Monitoring und erleichtert Client-Seitige Pagination.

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

    Warum: Konsistente, lesbare Logs bei Create-Operationen.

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
