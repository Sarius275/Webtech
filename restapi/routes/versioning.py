from fastapi import APIRouter

API_VERSION = "v1"

def create_versioned_router(prefix: str, tags: list) -> APIRouter:
    """
    Erstellt einen versionierten Router.

    Args:
        prefix: Der Router-Prefix (z.B. "/gods")
        tags: Die OpenAPI-Tags

    Returns:
        APIRouter: Versionierter Router
    """
    return APIRouter(
        prefix=f"/api/{API_VERSION}{prefix}",
        tags=tags
    )

def get_auth_router() -> APIRouter:
    return create_versioned_router("/auth", ["Authentication"])

def get_user_router() -> APIRouter:
    return create_versioned_router("/users", ["Users"])

def get_god_router() -> APIRouter:
    return create_versioned_router("/gods", ["Gods"])

def get_chat_router() -> APIRouter:
    return create_versioned_router("/chats", ["Chats"])

def get_llm_router() -> APIRouter:
    return create_versioned_router("/llm", ["LLM"])
