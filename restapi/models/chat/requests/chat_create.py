"""
Request-Model für die Erstellung eines Chats.
"""
from pydantic import BaseModel, Field
from typing import Optional


class ChatCreateRequestModel(BaseModel):
    """Request-Model für die Erstellung eines neuen Chats"""

    title: str = Field(..., min_length=1, max_length=200, description="Titel des Chats")
    god_id: str = Field(..., description="ID des Gottes für den Chat")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Gespräch mit Thor über Blitze",
                "god_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }
