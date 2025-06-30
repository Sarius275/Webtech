from fastapi import HTTPException, status
import logging

logger = logging.getLogger(__name__)


class TheogonyHTTPException(HTTPException):
    """Basis-Exception für Theogony-spezifische HTTP-Fehler."""
    pass


class EntityNotFoundError(TheogonyHTTPException):
    """Entity wurde nicht gefunden oder gehört nicht dem User."""
    def __init__(self, entity_type: str, entity_id: str = None):
        detail = f"{entity_type} nicht gefunden"
        if entity_id:
            detail += f" oder keine Berechtigung für {entity_id}"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class EntityAlreadyExistsError(TheogonyHTTPException):
    """Entity existiert bereits."""
    def __init__(self, entity_type: str, identifier: str):
        detail = f"{entity_type} mit {identifier} existiert bereits"
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class ValidationError(TheogonyHTTPException):
    """Validierungsfehler."""
    def __init__(self, message: str):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=message)


class InternalServerError(TheogonyHTTPException):
    """Interner Serverfehler."""
    def __init__(self, operation: str):
        detail = f"Fehler bei {operation}"
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
        logger.error(f"Internal server error: {detail}")


def handle_repository_error(operation: str, entity_type: str, e: Exception):
    """
    Zentrale Fehlerbehandlung für Repository-Operationen.

    Args:
        operation: Die durchgeführte Operation (z.B. "Erstellung", "Aktualisierung")
        entity_type: Der Entitätstyp (z.B. "Gott", "Chat")
        e: Die aufgetretene Exception

    Raises:
        InternalServerError: Immer, da alle Repository-Fehler als interne Fehler behandelt werden
    """
    logger.error(f"Fehler bei {operation} von {entity_type}: {e}")
    raise InternalServerError(f"{operation} von {entity_type}")
