import uuid
from datetime import datetime

from pydantic import BaseModel


class VoiceSampleOut(BaseModel):
    id: uuid.UUID
    validation_status: str
    extracted_features: dict[str, float | None]
    missing_features: list[str]
    created_at: datetime


class VoiceSamplesResponse(BaseModel):
    samples: list[VoiceSampleOut]
    has_valid_sample: bool
