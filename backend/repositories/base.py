from sqlalchemy.orm import DeclarativeBase
from functools import wraps
from typing import TypeVar, Callable

from sqlalchemy.orm import Session

from loguru import logger

T = TypeVar("T")

def __default_error_message__(message: str, exception: Exception):
    logger.error(f"{message}\n\n{exception}")

class Base(DeclarativeBase):
    """Basisklasse für alle SQLAlchemy-Modelle."""

    pass


class Repository:
    """Standard-Session-Handler für Datenbank-Operationen"""

    def __init__(self, database):
        self.database = database

    @staticmethod
    def with_session(error_message: str, exception_return_value=None) -> Callable:
        """
        Dekorator, der eine Datenbanksitzung erstellt und Fehler behandelt.

        Args:
            error_message: Fehlermeldung, die bei einer Ausnahme protokolliert wird
            exception_return_value: Rückgabewert im Fehlerfall
        """

        def decorator(func: Callable[..., T]) -> Callable[..., T | None]:
            @wraps(func)
            def wrapper(self: "Repository", *args, **kwargs) -> T | None:
                try:
                    with Session(self.database.engine) as session:
                        kwargs["session"] = session
                        result = func(self, *args, **kwargs)
                        return result
                except Exception as exception:
                    session.rollback()
                    __default_error_message__(error_message, exception)
                    return exception_return_value

            return wrapper

        return decorator
