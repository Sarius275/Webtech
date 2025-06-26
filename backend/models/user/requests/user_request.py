"""
Basis-Model für Benutzeranfragen mit ID.
"""
from pydantic import Field
from uuid import UUID
from backend.models.user.requests import RequestModel


class UserRequestModel(RequestModel):
    """Model für allgemeine User-Anfragen mit ID."""
    user_id: str = Field(..., description="UUID des Benutzers")
