"""
Model für Passwortänderungen.
"""
from pydantic import Field
from backend.models.user import UserRequestModel


class UserChangePasswordRequestModel(UserRequestModel):
    """Model für Passwortänderung."""
    old_password: str = Field(..., description="Aktuelles Passwort")
    new_password: str = Field(..., min_length=8, max_length=100,
                             description="Neues Passwort")
