from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from loguru import logger

from restapi.routes.auth import get_current_user
from restapi.routes.dependencies import get_user_service
from restapi.routes.exceptions import EntityAlreadyExistsError, EntityNotFoundError, ValidationError
from restapi.routes.response_handlers import success_response, created_response
from restapi.models.user import (
    UserCreateRequestModel,
    UserResponseModel,
    TokenResponseModel,
    UserLoginResponseModel
)
from restapi.models.user.user import User
from restapi.routes.versioning import get_auth_router, get_user_router
from restapi.settings import settings

auth_router = get_auth_router()
user_router = get_user_router()


@auth_router.post("/register", response_model=UserResponseModel, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserCreateRequestModel,
    user_service = Depends(get_user_service)
):
    try:
        user_response = user_service.create_user(user_data)
        return created_response(user_response, "Benutzer", user_data.username)
    except EntityAlreadyExistsError as already_exists_exception:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(already_exists_exception))
    except ValidationError as validation_exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(validation_exception))

@auth_router.post("/login", response_model=UserLoginResponseModel)
async def login_user(
    form_data: OAuth2PasswordRequestForm = Depends(),
    user_service = Depends(get_user_service)
):
    login_result = user_service.login_user(
        username=form_data.username,
        password=form_data.password,
        token_expire_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    )

    if not login_result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Ungültiger Benutzername oder Passwort",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_model = login_result["user"]
    token_model = TokenResponseModel(
        access_token=login_result["access_token"],
        token_type=login_result["token_type"],
        expires_in=login_result["expires_in"]
    )

    response = UserLoginResponseModel(user=user_model, token=token_model)
    return success_response(response, f"Benutzer {user_model.username} erfolgreich angemeldet")



@user_router.get("/me", response_model=UserResponseModel)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    user_service = Depends(get_user_service)
):
    try:
        user_response = user_service.get_user_by_id(current_user.id)
        return success_response(user_response, f"Benutzerinformationen für {user_response.username} abgerufen")
    except EntityNotFoundError as not_found_exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(not_found_exception))

@user_router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_user(
    current_user: User = Depends(get_current_user),
    user_service = Depends(get_user_service)
):
    try:
        user_service.delete_user(current_user.id)
        logger.info(f"Benutzer {current_user.username} erfolgreich gelöscht")
    except EntityNotFoundError as deletion_not_found_exception:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(deletion_not_found_exception))

@user_router.put("/me/password", status_code=status.HTTP_200_OK)
async def update_password(
    current_password: str,
    new_password: str,
    current_user: User = Depends(get_current_user),
    user_service = Depends(get_user_service)
):
    try:
        success = user_service.change_password(current_user.id, current_password, new_password)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwortänderung fehlgeschlagen"
            )
        logger.info(f"Benutzer {current_user.username} hat das Passwort geändert")
        return success_response({}, "Passwort erfolgreich geändert")
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@user_router.put("/me", status_code=status.HTTP_200_OK)
async def update_username(
    username: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    user_service = Depends(get_user_service)
):
    if username is None:
        return success_response({}, "Keine Änderungen vorgenommen")

    try:
        success = user_service.change_username(current_user.id, username)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Benutzername konnte nicht geändert werden"
            )
        logger.info(f"Benutzer {current_user.username} hat den Benutzernamen geändert zu {username}")
        return success_response({}, "Benutzername erfolgreich geändert")
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
