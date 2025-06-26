"""
Response-Model für Benutzer-Informationen.
"""
from pydantic import Field
from datetime import datetime
from backend.models.user.responses import ResponseModel


class UserResponseModel(ResponseModel):
    """Response-Model für Benutzer-Informationen."""
    id: str = Field(..., description="UUID des Benutzers")
    username: str = Field(..., description="Benutzername")
    is_active: bool = Field(..., description="Status des Benutzerkontos")
    created_at: datetime = Field(..., description="Erstellungsdatum")

    @classmethod
    def convert(cls, user):
        """
        Konvertiert ein User-Datenbankobjekt in ein UserResponseModel.

        Args:
            user: Das User-Datenbankobjekt

        Returns:
            UserResponseModel: Das erstellte Response-Model oder None
        """
        if user is None:
            return None

        return cls(
            id=str(user.id),
            username=user.username,
            is_active=user.is_active,
            created_at=user.created_at
        )
