from pydantic import Field
from restapi.models.user import UserResponseModel, TokenResponseModel
from restapi.models.user.responses import ResponseModel

class UserLoginResponseModel(ResponseModel):
    """Response-Model für erfolgreiche Benutzer-Logins."""
    user: UserResponseModel = Field(..., description="Informationen zum eingeloggten Benutzer")
    token: TokenResponseModel = Field(..., description="JWT-Access-Token")