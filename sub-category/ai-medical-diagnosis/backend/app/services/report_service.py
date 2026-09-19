"""PDF report generation (master prompt §47, Phase 20).

Append-only, same pattern as predictions/laboratory_results/voice_samples:
generating a report never overwrites a prior one — a visit re-reported
after a new prediction gets its own new `Report` row and its own new PDF
file, with `Report.prediction_id` recording exactly which prediction that
PDF actually describes (§29's "report versioning" concern from a later
review brief — a regenerated prediction never silently invalidates what an
already-downloaded PDF says, because that PDF describes a specific,
still-real prediction row that never changes underneath it).

Two layers, mirroring the split every other ML-adjacent service in this
project already uses (`prediction_service.py`/`predict.py`,
`shap_service.py`/`shap_explainer.py`): `_build_pdf` is pure rendering, no
DB; `generate_report` is the DB-aware orchestration that gathers a visit's
already-computed state (never recomputes a prediction, never invents a
value) and calls it.

Requires a prediction to already exist — §47's own section list (Prediction,
Probability/Confidence, Risk, SHAP) can't be honestly rendered without one,
so generation fails closed with `409 NO_PREDICTION_YET` rather than
producing a report with fabricated or silently-blank required sections.
"""
import uuid
from datetime import datetime, timezone
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.patient import Patient
from app.models.report import Report
from app.models.test_recommendation import TestRecommendation
from app.models.visit import Visit
from app.services import (
    audit_service,
    laboratory_service,
    prediction_service,
    risk_service,
    shap_service,
    symptom_service,
    voice_service,
)

MEDIA_ROOT = Path(__file__).resolve().parent.parent  # backend/app/
MEDIA_DIR = MEDIA_ROOT / "media" / "reports"

_DISCLAIMER = (
    "This system provides AI-assisted decision-support information for demonstration and "
    "educational purposes. It is not a substitute for professional medical diagnosis, "
    "treatment or emergency care. Predictions are estimated probabilities from a machine "
    "learning model, never a confirmed diagnosis. SHAP values describe model behavior, not "
    "medical causation."
)

_PREDICTION_LABELS = {
    "heart_disease_present": "Heart Disease Indicators Present",
    "no_heart_disease": "No Heart Disease Indicators Detected",
    "diabetes_present": "Diabetes Indicators Present",
    "no_diabetes": "No Diabetes Indicators Detected",
    "parkinsons_present": "Parkinson's Voice Indicators Present",
    "no_parkinsons": "No Parkinson's Voice Indicators Detected",
}

_CONDITION_LABELS = {
    "heart_disease": "Heart Disease",
    "diabetes": "Diabetes",
    "parkinsons": "Parkinson's (Voice)",
}


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("ReportTitle", parent=base["Title"], fontSize=18, spaceAfter=4),
        "subtitle": ParagraphStyle("ReportSubtitle", parent=base["Normal"], fontSize=10, textColor=colors.grey),
        "section": ParagraphStyle(
            "SectionHeading", parent=base["Heading2"], fontSize=13, spaceBefore=16, spaceAfter=6,
            textColor=colors.HexColor("#1D4363"),
        ),
        "body": ParagraphStyle("ReportBody", parent=base["Normal"], fontSize=10, leading=14),
        "muted": ParagraphStyle("ReportMuted", parent=base["Normal"], fontSize=8.5, textColor=colors.grey, leading=12),
    }


def _kv_table(rows: list[list[str]], col_widths: list[float] | None = None) -> Table:
    """Two-column label/value pairs — the label (column 0) is bold on every
    row, since there's no header row at all in this shape."""
    table = Table(rows, colWidths=col_widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1D4363")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#DEE2E7")),
            ]
        )
    )
    return table


def _header_table(rows: list[list[str]], col_widths: list[float] | None = None) -> Table:
    """Rows with a real header row (row 0) — the header row is bold across
    every column, not just the first, and gets its own underline separating
    it from the data rows below."""
    table = Table(rows, colWidths=col_widths, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1D4363")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 0), (-1, 0), 0.75, colors.HexColor("#1D4363")),
                ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor("#DEE2E7")),
            ]
        )
    )
    return table


def _build_pdf(path: Path, context: dict) -> None:
    """Pure rendering — every value here is read from `context`, never
    computed or looked up; the caller (`generate_report`) is the only place
    that touches the database."""
    styles = _styles()
    doc = SimpleDocTemplate(
        str(path), pagesize=letter,
        topMargin=0.75 * inch, bottomMargin=0.75 * inch, leftMargin=0.75 * inch, rightMargin=0.75 * inch,
    )
    story = []

    # Title
    story.append(Paragraph("AI-Assisted Decision-Support Report", styles["title"]))
    story.append(Paragraph(
        f"Generated {context['generated_at']} · Model version {context['prediction'].model_version}",
        styles["subtitle"],
    ))
    story.append(HRFlowable(width="100%", color=colors.HexColor("#DEE2E7"), spaceBefore=8, spaceAfter=4))

    # 1. Patient information
    story.append(Paragraph("1. Patient Information", styles["section"]))
    story.append(_kv_table([
        ["Name", context["patient"].full_name],
        ["Email", context["patient_email"]],
    ], col_widths=[1.5 * inch, 4.5 * inch]))

    # 2. Visit information
    story.append(Paragraph("2. Visit Information", styles["section"]))
    story.append(_kv_table([
        ["Condition", _CONDITION_LABELS.get(context["visit"].condition_type, context["visit"].condition_type)],
        ["Visit created", str(context["visit"].created_at.date())],
        ["Visit status", context["visit"].status],
    ], col_widths=[1.5 * inch, 4.5 * inch]))

    # 3. Symptoms
    story.append(Paragraph("3. Symptoms", styles["section"]))
    if context["symptoms"]:
        rows = [["Symptom", "Duration", "Severity"]]
        for s in context["symptoms"]:
            rows.append([s.symptom.name, s.duration or "—", s.severity or "—"])
        story.append(_header_table(rows, col_widths=[2.5 * inch, 2 * inch, 1.5 * inch]))
    else:
        story.append(Paragraph("None recorded.", styles["body"]))

    # 4. Recommended tests
    story.append(Paragraph("4. Recommended Tests", styles["section"]))
    if context["test_recommendations"]:
        rows = [["Test", "Priority", "Rule"]]
        for r in context["test_recommendations"]:
            rows.append([r.test_name, r.priority, f"{r.rule_id} v{r.rule_version}"])
        story.append(_header_table(rows, col_widths=[3 * inch, 1.5 * inch, 1.5 * inch]))
    else:
        story.append(Paragraph("None recommended.", styles["body"]))

    # 5. Laboratory / voice results
    heading = "5. Voice-Acoustic Results" if context["visit"].condition_type == "parkinsons" else "5. Laboratory Results"
    story.append(Paragraph(heading, styles["section"]))
    if context["visit"].condition_type == "parkinsons":
        samples = context["lab_or_voice"]
        if samples:
            latest = samples[-1]
            n_extracted = len(latest.extracted_features or {})
            story.append(Paragraph(
                f"Latest recording: validation status {latest.validation_status}, "
                f"{n_extracted} acoustic features extracted. Missing: "
                f"{', '.join(latest.missing_features) if latest.missing_features else 'none'}.",
                styles["body"],
            ))
        else:
            story.append(Paragraph("No voice recording submitted.", styles["body"]))
    else:
        results = context["lab_or_voice"]
        if results:
            rows = [["Test", "Value", "Status"]]
            for r in results:
                value = f"{r.value} {r.unit}" if r.value and r.unit else (r.value or "(missing)")
                rows.append([r.test_name, value, r.validation_status])
            story.append(_header_table(rows, col_widths=[2.5 * inch, 2.5 * inch, 1 * inch]))
        else:
            story.append(Paragraph("No laboratory results submitted.", styles["body"]))

    # 6-7. Prediction, probability/confidence
    story.append(Paragraph("6. Prediction", styles["section"]))
    prediction = context["prediction"]
    story.append(Paragraph(
        f"The model predicts <b>{_PREDICTION_LABELS.get(prediction.predicted_class, prediction.predicted_class)}</b> "
        f"with an estimated probability of {float(prediction.probability):.0%}.",
        styles["body"],
    ))
    story.append(Paragraph("7. Probability &amp; Calibrated Confidence", styles["section"]))
    story.append(_kv_table([
        ["Estimated probability", f"{float(prediction.probability):.1%}"],
        ["Calibrated confidence", prediction.confidence_label],
        ["Uncertainty state", prediction.uncertainty_state],
        ["Feature completeness", f"{float(prediction.feature_completeness):.0%}"],
    ], col_widths=[2 * inch, 4 * inch]))

    # 8. Risk
    story.append(Paragraph("8. Risk Assessment", styles["section"]))
    risk = context["risk"]
    if risk is not None:
        story.append(_kv_table([
            ["Risk level", risk.risk_level],
            ["Professional review", "Required" if risk.requires_professional_review else "Not flagged"],
            ["Reason", risk.reason],
        ], col_widths=[2 * inch, 4 * inch]))
    else:
        story.append(Paragraph("No risk assessment available for this prediction.", styles["body"]))

    # 9. SHAP explanation
    story.append(Paragraph("9. Explanation (SHAP)", styles["section"]))
    explanation = context["explanation"]
    if explanation is not None:
        top_pos = explanation.shap_values.get("top_positive_contributors", [])[:5]
        top_neg = explanation.shap_values.get("top_negative_contributors", [])[:5]
        if top_pos:
            rows = [["Feature increasing the prediction", "Contribution"]]
            for c in top_pos:
                rows.append([c["feature"], f"{c['shap_value']:+.3f}"])
            story.append(_header_table(rows, col_widths=[4 * inch, 2 * inch]))
        if top_neg:
            story.append(Spacer(1, 6))
            rows = [["Feature decreasing the prediction", "Contribution"]]
            for c in top_neg:
                rows.append([c["feature"], f"{c['shap_value']:+.3f}"])
            story.append(_header_table(rows, col_widths=[4 * inch, 2 * inch]))
        story.append(Paragraph(
            "These values describe how each factor contributed to the model's calibrated output — "
            "they do not establish medical causation.",
            styles["muted"],
        ))
    else:
        story.append(Paragraph("No explanation available for this prediction.", styles["body"]))

    # 10. Professional review recommendation
    story.append(Paragraph("10. Professional Review Recommendation", styles["section"]))
    if context["requires_professional_review"]:
        story.append(Paragraph(
            "<b>This assessment recommends professional review.</b> A qualified healthcare professional "
            "should evaluate this visit's full information before any decision is made.",
            styles["body"],
        ))
    else:
        story.append(Paragraph(
            "This assessment does not trigger the configured escalation rules. Routine clinical "
            "consultation remains recommended for any health concern.",
            styles["body"],
        ))

    # 11. Disclaimer
    story.append(Paragraph("11. Disclaimer", styles["section"]))
    story.append(Paragraph(_DISCLAIMER, styles["muted"]))

    doc.build(story)


def _gather_context(db: Session, visit: Visit, patient: Patient) -> dict:
    prediction = prediction_service.get_latest_prediction(db, visit)
    if prediction is None:
        raise AppError(
            "NO_PREDICTION_YET",
            "A prediction must be generated for this visit before a report can be created.",
            409,
        )

    risk = risk_service.get_risk_assessment(db, prediction.id)
    explanation = shap_service.get_local_explanation(db, prediction.id)
    symptoms = symptom_service.get_structured_symptoms_for_visit(db, visit)
    test_recommendations = (
        db.query(TestRecommendation)
        .filter(TestRecommendation.visit_id == visit.id)
        .order_by(TestRecommendation.created_at)
        .all()
    )
    lab_or_voice = (
        voice_service.get_results_for_visit(db, visit)
        if visit.condition_type == "parkinsons"
        else laboratory_service.get_results_for_visit(db, visit)
    )
    requires_review = risk.requires_professional_review if risk is not None else visit.requires_professional_review

    return {
        "patient": patient,
        "patient_email": patient.user.email,
        "visit": visit,
        "prediction": prediction,
        "risk": risk,
        "explanation": explanation,
        "symptoms": symptoms,
        "test_recommendations": test_recommendations,
        "lab_or_voice": lab_or_voice,
        "requires_professional_review": requires_review,
        # The actual moment this PDF is being built — deliberately distinct
        # from prediction.created_at (a caught-before-shipping bug: an
        # earlier draft used the prediction's own timestamp here, which is
        # wrong the moment a report is generated any time after the
        # prediction it describes — sometimes much later).
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def generate_report(db: Session, visit: Visit, patient: Patient, ip_address: str | None = None) -> Report:
    context = _gather_context(db, visit, patient)

    visit_dir = MEDIA_DIR / str(visit.id)
    visit_dir.mkdir(parents=True, exist_ok=True)
    report_id = uuid.uuid4()
    pdf_path = visit_dir / f"{report_id}.pdf"

    _build_pdf(pdf_path, context)

    record = Report(
        id=report_id,
        visit_id=visit.id,
        storage_path=str(pdf_path.relative_to(MEDIA_ROOT)),
        prediction_id=context["prediction"].id,
    )
    try:
        db.add(record)
        audit_service.log_action(
            db,
            user_id=patient.user_id,
            action="report_generated",
            resource_type="report",
            resource_id=record.id,
            ip_address=ip_address,
        )
        db.commit()
    except Exception:
        db.rollback()
        pdf_path.unlink(missing_ok=True)  # never leave an orphaned PDF for a row that didn't commit
        raise
    db.refresh(record)
    return record


def get_latest_report(db: Session, visit: Visit) -> Report | None:
    return (
        db.query(Report)
        .filter(Report.visit_id == visit.id, Report.deleted_at.is_(None))
        .order_by(Report.generated_at.desc())
        .first()
    )


def resolve_report_path(report: Report) -> Path:
    return MEDIA_ROOT / report.storage_path
