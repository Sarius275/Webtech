"""
Model für Benutzernamen-Änderung.
"""
from pydantic import Field
from backend.models.user import UserRequestModel


class UserChangeUsernameRequestModel(UserRequestModel):
    """Model für Namensänderung."""
    new_username: str = Field(..., min_length=3, max_length=50,
                             description="Neuer Benutzername")
