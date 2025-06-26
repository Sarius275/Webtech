"""
Model für Benutzerlöschung.
"""
from pydantic import Field
from backend.models.user import UserRequestModel


class UserDeleteRequestModel(UserRequestModel):
    """Model für Benutzerlöschung."""
    username: str = Field(..., description="Zur Bestätigung der Löschung")
