"""Schema for POST /api/v1/reports/{visit_id} (master prompt §47, Phase 20).
The response is metadata only — the PDF bytes themselves are only ever
served by GET /api/v1/reports/{visit_id}, never embedded in a JSON body."""
import uuid
from datetime import datetime

from pydantic import BaseModel


class ReportOut(BaseModel):
    id: uuid.UUID
    visit_id: uuid.UUID
    prediction_id: uuid.UUID
    generated_at: datetime
