from uuid import UUID
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class GodResponseModel(BaseModel):
    """Response-Model für Götter-Informationen"""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    mythology: str
    domain: str
    description: Optional[str] = None
    personality: Optional[str] = None
    appearance: Optional[str] = None
    powers: Optional[str] = None
    background_story: Optional[str] = None
    user_id: UUID
    created_at: datetime
    updated_at: Optional[datetime] = None

    @classmethod
    def convert(cls, god):
        """
        Konvertiert eine God-Entity zu einem Response-Model.

        Args:
            god: Die God-Entity aus der Datenbank

        Returns:
            GodResponseModel: Das konvertierte Response-Model
        """
        return cls.model_validate(god)
