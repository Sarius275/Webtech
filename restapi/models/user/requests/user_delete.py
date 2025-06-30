"""
Model für Benutzerlöschung.
"""
from pydantic import Field
from restapi.models.user import UserRequestModel


class UserDeleteRequestModel(UserRequestModel):
    """Model für Benutzerlöschung."""
    username: str = Field(..., description="Zur Bestätigung der Löschung")
