"""DB-side model registry writer (master prompt §29). Called by each
condition's app/ml/training/train_{condition_type}.py once a training run
completes — the file-based artifacts in app/ml/registry/ and this table
are always written together so the two never drift out of sync.
"""
from sqlalchemy.orm import Session

from app.models.model_version import ModelVersion


def register_version(
    db: Session,
    *,
    model_name: str,
    version: str,
    algorithm: str,
    dataset_version: str,
    feature_version: str,
    hyperparameters: dict,
    evaluation_metrics: dict,
) -> ModelVersion:
    try:
        # Scoped to this model_name only: with the multi-disease expansion,
        # each condition has its own independently-active model, so
        # retraining "diabetes" must never supersede "heart_disease"'s row.
        db.query(ModelVersion).filter(
            ModelVersion.model_name == model_name, ModelVersion.status == "active"
        ).update({"status": "superseded"})

        record = ModelVersion(
            model_name=model_name,
            version=version,
            algorithm=algorithm,
            dataset_version=dataset_version,
            feature_version=feature_version,
            hyperparameters=hyperparameters,
            evaluation_metrics=evaluation_metrics,
            status="active",
        )
        db.add(record)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(record)
    return record
