"""
Response-Model für JWT-Token.
"""
from pydantic import Field
from backend.models.user.responses import ResponseModel


class TokenResponseModel(ResponseModel):
    """Response-Model für JWT-Token."""
    access_token: str = Field(..., description="JWT-Access-Token")
    token_type: str = Field(..., description="Token-Typ (z.B. 'bearer')")
    expires_in: int = Field(..., description="Token-Gültigkeit in Sekunden")
