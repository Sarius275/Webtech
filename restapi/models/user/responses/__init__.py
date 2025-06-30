"""
Basis-Klassen für Response-Models.
"""
from pydantic import BaseModel

class ResponseModel(BaseModel):
    """Basis-Klasse für alle Response-Models."""

    class Config:
        """Pydantic-Konfiguration."""
        from_attributes = True

__all__ = ["ResponseModel"]