import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_patient
from app.core.exceptions import AppError
from app.db.database import get_db
from app.models.patient import Patient
from app.models.voice_sample import VoiceSample
from app.schemas.voice_sample import VoiceSampleOut, VoiceSamplesResponse
from app.services import visit_service, voice_service

router = APIRouter(prefix="/api/v1/voice-samples", tags=["voice-samples"])

# A few minutes of audio at typical browser-recorded bitrates.
_MAX_UPLOAD_BYTES = 20 * 1024 * 1024


def _to_response(samples: list[VoiceSample]) -> VoiceSamplesResponse:
    return VoiceSamplesResponse(
        samples=[
            VoiceSampleOut(
                id=s.id,
                validation_status=s.validation_status,
                extracted_features=s.extracted_features,
                missing_features=s.missing_features,
                created_at=s.created_at,
            )
            for s in samples
        ],
        has_valid_sample=any(s.validation_status == "valid" for s in samples),
    )


@router.post("", response_model=VoiceSamplesResponse, status_code=201)
async def upload_voice_sample(
    visit_id: uuid.UUID = Form(...),
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VoiceSamplesResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    if visit.condition_type != "parkinsons":
        raise AppError(
            "CONDITION_MISMATCH",
            "Voice samples can only be submitted for a parkinsons assessment.",
            409,
        )

    upload_bytes = await audio.read()
    if not upload_bytes:
        raise AppError("EMPTY_UPLOAD", "No audio data was received.", 400)
    if len(upload_bytes) > _MAX_UPLOAD_BYTES:
        raise AppError("UPLOAD_TOO_LARGE", "Audio upload exceeds the size limit.", 413)

    voice_service.save_and_analyze(db, visit, upload_bytes, audio.filename)

    return _to_response(voice_service.get_results_for_visit(db, visit))


@router.get("", response_model=VoiceSamplesResponse)
def get_voice_samples(
    visit_id: uuid.UUID = Query(...),
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> VoiceSamplesResponse:
    visit = visit_service.get_owned_visit(db, patient, visit_id)
    return _to_response(voice_service.get_results_for_visit(db, visit))
