"""
Model für die Benutzerregistrierung.
"""
from pydantic import Field
from restapi.models.user.requests import RequestModel


class UserCreateRequestModel(RequestModel):
    """Model für die Benutzerregistrierung."""
    username: str = Field(..., min_length=3, max_length=50,
                         description="Eindeutiger Benutzername")
    password: str = Field(..., min_length=8, max_length=100,
                         description="Passwort (wird gehasht gespeichert)")