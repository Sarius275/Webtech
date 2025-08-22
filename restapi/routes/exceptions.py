from uuid import UUID

from fastapi import HTTPException, status
from loguru import logger


class TheogonyHTTPException(HTTPException):
    """Basisklasse für Theogony-spezifische HTTP-Fehler.

    Zweck/Warum:
    - Einheitlicher Typ für projektspezifische Fehlerbedingungen
    - Erleichtert differenzierte Behandlung in Middleware/Handlern
    """
    pass


class EntityNotFoundError(TheogonyHTTPException):
    """Wird ausgelöst, wenn eine Entität nicht existiert oder dem Benutzer nicht gehört."""
    def __init__(self, entity_type: str, entity_id: UUID = None):
        detail = f"{entity_type} nicht gefunden"
        if entity_id:
            detail += f" oder keine Berechtigung für {entity_id}"
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class EntityAlreadyExistsError(TheogonyHTTPException):
    """Wird ausgelöst, wenn eine Entität mit dem gegebenen Schlüssel bereits existiert."""
    def __init__(self, entity_type: str, identifier: str):
        detail = f"{entity_type} mit {identifier} existiert bereits"
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


class ValidationError(TheogonyHTTPException):
    """Wird ausgelöst, wenn Eingabedaten gegen Validierungsregeln verstoßen."""
    def __init__(self, message: str):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=message)


class InternalServerError(TheogonyHTTPException):
    """Generischer interner Serverfehler (z. B. für Repository-/DB-Fehler)."""
    def __init__(self, operation: str):
        detail = f"Fehler bei {operation}"
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)
        logger.error(f"Internal server error: {detail}")


def handle_repository_error(operation: str, entity_type: str, exception_details: Exception):
    """
    Zentrale Fehlerbehandlung für Repository-Operationen.

    Warum: Konsistente Abbildung interner Fehler auf HTTP 500, inklusive detailliertem Logging
    mit Kontext (Operation und Entität), ohne interne Implementierungsdetails nach außen
    zu leaken.

    Args:
        operation: Durchgeführte Operation (z. B. "Erstellung", "Aktualisierung", "Abrufen")
        entity_type: Betroffener Entitätstyp (z. B. "Gott", "Chat")
        exception_details: die aufgetretene Exception (für Logging und Diagnose)

    Raises:
        InternalServerError: Immer, da alle Repository-Fehler als interne Fehler behandelt werden
    """
    # logger.exception schreibt den Stacktrace mit – hilfreich für Diagnose in Logs
    logger.exception(f"Fehler bei {operation} von {entity_type}: {exception_details}")
    raise InternalServerError(f"{operation} von {entity_type}")
