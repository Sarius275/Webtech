"""
Request-Model für das Senden einer Chat-Nachricht.
"""
from pydantic import BaseModel, Field


class ChatMessageCreateRequestModel(BaseModel):
    """Request-Model für das Senden einer neuen Chat-Nachricht"""

    content: str = Field(..., min_length=1, max_length=5000, description="Inhalt der Nachricht")

    class Config:
        json_schema_extra = {
            "example": {
                "content": "Hallo Thor, kannst du mir etwas über deine Kräfte erzählen?"
            }
        }
