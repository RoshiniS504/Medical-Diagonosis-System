"""Doctor directory schemas (master prompt §32-34). `DoctorOut.
next_available_slot_at` is always a real row from `appointment_slots`
(app/services/doctor_service.py) or `null` — never fabricated (§54-55).

`specialty` is the specialty's stable `slug` (e.g. "cardiology"), not a
display name — matches `app/rules/specialist_mapping.json` and the
`?specialty=` directory filter directly; the frontend renders it with light
text transforms (underscore->space, capitalize) rather than the backend
maintaining a separate display-name field.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel


class DoctorOut(BaseModel):
    id: uuid.UUID
    full_name: str
    specialty: str
    hospital_affiliation: str | None
    professional_bio: str | None
    years_experience: int | None
    # Null means genuinely no open slot was found — render the §55
    # "no available appointment slots" state, never an invented one.
    next_available_slot_at: datetime | None


class AppointmentSlotOut(BaseModel):
    id: uuid.UUID
    start_time: datetime
    end_time: datetime
