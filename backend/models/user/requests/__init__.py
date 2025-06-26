"""
Request-Models für User-Operationen.
"""
from pydantic import BaseModel

class RequestModel(BaseModel):
    """Basis-Klasse für alle Request-Models."""

    class Config:
        """Pydantic-Konfiguration."""
        from_attributes = True

__all__ = ["RequestModel"]