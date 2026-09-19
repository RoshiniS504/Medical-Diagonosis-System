"""Handles voice-sample upload, storage, and feature extraction for
condition_type=parkinsons (multi-disease expansion Sub-phase C). Audio
files are stored on disk (git-ignored, backend/app/media/voice_samples/)
— never in the database and never committed; only the extracted numeric
features are persisted (master prompt §17's "never fabricate" spirit
applied to voice data: store what was actually measured, mark the rest
missing).

Append-only, same pattern as laboratory_results: a re-recording adds a new
VoiceSample row rather than overwriting the old one; the latest *valid*
one is authoritative for prediction.
"""
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging import logger
from app.ml.inference.voice_feature_extraction import VoiceExtractionError, convert_to_wav, extract_features
from app.models.visit import Visit
from app.models.voice_sample import VoiceSample
from app.services import visit_state

MEDIA_ROOT = Path(__file__).resolve().parent.parent  # backend/app/
MEDIA_DIR = MEDIA_ROOT / "media" / "voice_samples"


def save_and_analyze(db: Session, visit: Visit, upload_bytes: bytes, original_filename: str | None) -> VoiceSample:
    visit_dir = MEDIA_DIR / str(visit.id)
    visit_dir.mkdir(parents=True, exist_ok=True)

    sample_id = uuid.uuid4()
    raw_path = visit_dir / f"{sample_id}_upload"
    wav_path = visit_dir / f"{sample_id}.wav"
    raw_path.write_bytes(upload_bytes)

    try:
        convert_to_wav(raw_path, wav_path)
        features = extract_features(wav_path)
        validation_status = "valid"
        extracted_features = features.values
        missing_features = features.missing_features
        stored_audio_path = wav_path
    except VoiceExtractionError as exc:
        logger.warning("Voice sample extraction failed for visit %s: %s", visit.id, exc)
        validation_status = "invalid"
        extracted_features = {}
        missing_features = []
        # Keep whatever raw upload we have as the stored reference — never
        # discard the only artifact of a failed attempt without a trace.
        # A partially-converted WAV (conversion succeeded, extraction
        # failed on e.g. a too-short recording) would otherwise be orphaned
        # — clean it up since raw_path is what's kept instead.
        wav_path.unlink(missing_ok=True)
        stored_audio_path = raw_path
    finally:
        if raw_path.exists() and raw_path != stored_audio_path:
            raw_path.unlink(missing_ok=True)

    record = VoiceSample(
        visit_id=visit.id,
        audio_path=str(stored_audio_path.relative_to(MEDIA_ROOT)),
        original_filename=original_filename,
        extracted_features=extracted_features,
        missing_features=missing_features,
        validation_status=validation_status,
    )

    try:
        db.add(record)
        db.flush()  # makes this new row visible to the readiness check below, without committing yet
        ready = has_valid_voice_sample(db, visit)
        visit_state.set_status(visit, visit_state.READY_FOR_PREDICTION if ready else visit_state.DATA_COLLECTION)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(record)
    return record


def get_results_for_visit(db: Session, visit: Visit) -> list[VoiceSample]:
    return (
        db.query(VoiceSample)
        .filter(VoiceSample.visit_id == visit.id)
        .order_by(VoiceSample.created_at)
        .all()
    )


def latest_valid_sample(db: Session, visit: Visit) -> VoiceSample | None:
    return (
        db.query(VoiceSample)
        .filter(VoiceSample.visit_id == visit.id, VoiceSample.validation_status == "valid")
        .order_by(VoiceSample.created_at.desc())
        .first()
    )


def has_valid_voice_sample(db: Session, visit: Visit) -> bool:
    return latest_valid_sample(db, visit) is not None
