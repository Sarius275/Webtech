"""
Model für den Benutzer-Login.
"""
from pydantic import Field
from backend.models.user.requests import RequestModel


class UserLoginRequestModel(RequestModel):
    """Model für Benutzer-Login."""
    username: str = Field(..., description="Benutzername")
    password: str = Field(..., description="Passwort")
