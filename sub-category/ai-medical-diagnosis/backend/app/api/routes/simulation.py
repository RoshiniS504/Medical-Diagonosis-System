"""What-if prediction simulator endpoints (simulation_service.py). GET
returns the sliders/dropdowns the frontend should render (bounds, allowed
values, the patient's real current value for each); POST runs one
transient simulation and returns its result. Neither call writes a new
Prediction, RiskAssessment, or PredictionExplanation row — see
simulation_service.py's module docstring.
"""
import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_patient
from app.core.rate_limit import simulate_rate_limiter
from app.db.database import get_db
from app.models.patient import Patient
from app.schemas.simulation import SimulationOptionsResponse, SimulationRequest, SimulationResponse
from app.services import audit_service, prediction_service, simulation_service

router = APIRouter(
    prefix="/api/v1/predictions",
    tags=["simulation"],
    dependencies=[Depends(simulate_rate_limiter)],
)


@router.get("/{prediction_id}/simulate", response_model=SimulationOptionsResponse)
def get_simulation_options(
    prediction_id: uuid.UUID,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> SimulationOptionsResponse:
    prediction = prediction_service.get_owned_prediction(db, patient, prediction_id)
    options = simulation_service.get_options(db, patient, prediction)
    return SimulationOptionsResponse(
        condition_type=options.condition_type,
        supported=options.supported,
        baseline_probability=options.baseline_probability,
        features=[
            {
                "feature_name": f.feature_name,
                "label": f.label,
                "value_type": f.value_type,
                "unit": f.unit,
                "plausible_min": f.plausible_min,
                "plausible_max": f.plausible_max,
                "allowed_values": f.allowed_values,
                "current_value": f.current_value,
            }
            for f in options.features
        ],
    )


@router.post("/{prediction_id}/simulate", response_model=SimulationResponse)
def run_simulation(
    prediction_id: uuid.UUID,
    payload: SimulationRequest,
    request: Request,
    db: Session = Depends(get_db),
    patient: Patient = Depends(get_current_patient),
) -> SimulationResponse:
    prediction = prediction_service.get_owned_prediction(db, patient, prediction_id)
    result = simulation_service.simulate(db, patient, prediction, payload.overrides)

    audit_service.log_action(
        db,
        user_id=patient.user_id,
        action="prediction_simulated",
        resource_type="prediction",
        resource_id=prediction.id,
        ip_address=client_ip(request),
    )
    db.commit()

    return SimulationResponse(
        predicted_class=result.predicted_class,
        probability=result.probability,
        baseline_probability=result.baseline_probability,
        probability_delta=result.probability_delta,
        confidence_label=result.confidence_label,
        uncertainty_state=result.uncertainty_state,
        risk_level=result.risk_level,
        requires_professional_review=result.requires_professional_review,
        base_value=result.base_value,
        top_positive_contributors=result.top_positive_contributors,
        top_negative_contributors=result.top_negative_contributors,
    )
