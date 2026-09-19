import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class LaboratoryResultInput(BaseModel):
    test_name: str = Field(min_length=1, max_length=100)
    # None / blank = explicitly "not available yet" -> validation_status="missing".
    # A plain string on the wire (not a JSON number) since a result can be
    # categorical (an ECG reading) as well as numeric — see
    # app/services/laboratory_service.py.
    value: str | None = Field(default=None, max_length=100)
    unit: str | None = Field(default=None, max_length=50)


class LaboratoryResultsSubmission(BaseModel):
    visit_id: uuid.UUID
    results: list[LaboratoryResultInput] = Field(min_length=1)


class LaboratoryResultOut(BaseModel):
    id: uuid.UUID
    test_name: str
    value: str | None
    unit: str | None
    reference_range: str | None
    validation_status: str
    created_at: datetime


class LaboratoryResultsResponse(BaseModel):
    results: list[LaboratoryResultOut]
    # True only once every distinct test recommended for this visit has at
    # least one valid result — gates the ML prediction step (Phase 14).
    all_recommended_tests_valid: bool
