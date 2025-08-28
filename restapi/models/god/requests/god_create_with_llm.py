from pydantic import BaseModel, Field

class GodCreateWithLLMRequestModel(BaseModel):
    """Request-Model für die Erstellung eines neuen Gottes mit der Hilfe vom LLM"""

    mythology: str = Field(..., min_length=1, max_length=100, description="Mythologie (griechisch, nordisch, etc.)")
    domain: str = Field(..., min_length=1, max_length=500, description="Zuständigkeitsbereich des Gottes")
    basic_concept: str = Field(..., min_length=1, max_length=1000, description="Grundkonzept oder Thema des Gottes")

    class Config:
        json_schema_extra = {
            "example": {
                "mythology": "nordisch",
                "domain": "Donner und Kampf",
                "basic_concept": "Ein mächtiger Gott des Donners, der für Gerechtigkeit kämpft"
            }
        }
