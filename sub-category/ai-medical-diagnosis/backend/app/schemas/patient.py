import uuid
from datetime import date, datetime

from pydantic import BaseModel


class PatientProfile(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    date_of_birth: date | None
    sex: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PatientProfileUpdate(BaseModel):
    full_name: str | None = None
    date_of_birth: date | None = None
    sex: str | None = None
