# AI Medical Diagnosis Decision-Support System

A multi-disease academic decision-support system: patient-reported symptoms
→ a versioned, transparent rule engine's test recommendations → validated
laboratory results (or, for Parkinson's, a voice recording) → a calibrated
machine-learning prediction — built with secure auth, audit logging, and a
Docker Compose deployment. Three conditions are wired end-to-end today:
**heart disease**, **diabetes**, and **Parkinson's** (via voice-acoustic
analysis of a sustained-vowel recording).

> **This is a decision-support / academic demonstration system.** It is not an
> autonomous doctor, not a diagnostic device, and not a substitute for
> professional medical care. See [`docs/13-privacy.md`](docs/13-privacy.md)
> and the in-app disclaimer.

Full specification: [`../AI_Medical_Diagnosis_Master_Prompt.md`](../AI_Medical_Diagnosis_Master_Prompt.md).
**Build status / phase tracker (the authoritative, up-to-date source):**
[`PROGRESS.md`](PROGRESS.md).

## What's actually built vs. planned

| | Status |
|---|---|
| Auth (register/login/JWT/Argon2id), patient profile, audit logging | ✅ Built |
| Symptom capture (text + voice), rule-based test recommendation | ✅ Built, all 3 conditions |
| Laboratory result entry + validation | ✅ Built, heart_disease + diabetes |
| Voice recording + acoustic feature extraction (Praat/ffmpeg/nolds) | ✅ Built, parkinsons — 18 of 22 features real; 4 explicitly not implemented (no established library equivalent) |
| ML training/inference code (all 3 conditions) | ✅ Code complete, **not yet executed** — no Python interpreter in the environment this was built in; run it yourself (`backend/app/ml/README.md`) |
| Prediction API | ✅ Built — fails closed with `503` until a model is actually trained |
| Calibrated confidence label (HIGH/MODERATE/LOW + uncertainty state) | ✅ Built, all 3 conditions |
| SHAP local + global explanation | ✅ Built, all 3 conditions — model-agnostic explainer (not algorithm-specific), see `docs/10-xai-methodology.md` |
| Risk engine (LOW/MODERATE/HIGH/UNCERTAIN + professional-review escalation) | ✅ Built, all 3 conditions — see `docs/11-confidence-risk.md`'s decision table |
| Conversational assistant, PDF reports | ⬜ Not started |

See [`PROGRESS.md`](PROGRESS.md) for the full phase-by-phase breakdown,
what each phase actually built, and every bug caught and fixed along the
way.

## Workflow (target — see table above for what's live today)

```
Symptoms → Rule-Based Test Recommendation → Laboratory Results → Validation
  → ML Prediction → Calibrated Confidence → SHAP Explanation → Risk Assessment
  → Professional Review Recommendation → Contextual Conversation → Visit History
  → PDF Report → Secure Cloud Storage
```

## Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS, React Hook Form, Zod, Recharts (SHAP bar chart) |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Auth | JWT, Argon2id |
| ML | pandas, NumPy, scikit-learn, joblib, SHAP (model-agnostic local/global explanations), praat-parselmouth + nolds (voice-acoustic features), ffmpeg (audio transcoding) |
| Testing | Pytest (real suite; Playwright e2e planned) |
| Deployment | Docker, Docker Compose (AWS-ready architecture, not yet cloud-deployed) |

Not yet in the stack: the Anthropic Claude conversational assistant,
ReportLab PDF generation, and shadcn/ui — all planned per `PROGRESS.md`,
not implemented, so not claimed here until they are.

## Datasets

Three user-supplied CSVs, committed at `backend/app/ml/datasets/{condition}/`
(no network fetch): `heart_disease/heart.csv` (Kaggle Heart Failure
Prediction, 918 rows), `diabetes/diabetes.csv` (Pima Indians, 768 rows),
`parkinsons/parkinsons.csv` (Oxford voice dataset, 195 recordings from 31
subjects). See `docs/06-dataset.md` for verified data-quality quirks,
license notes, and limitations.

## Documentation

See [`docs/`](docs/) for the full planning package: requirements, architecture,
database design, API design, dataset/data dictionary, ML methodology, XAI
methodology, confidence/risk design, security, privacy, testing, deployment,
requirement traceability, risk register, and viva prep.

## Local development

```bash
cp .env.example .env         # fill in secrets before running
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000 (health check: `GET /health`)
- API docs: http://localhost:8000/docs

Once running, train a model before predictions will work:

```bash
cd backend
python -m app.ml.training.train_heart_disease
python -m app.ml.training.train_diabetes
python -m app.ml.training.train_parkinsons
```

## Disclaimer

This system provides AI-assisted decision-support information for
demonstration and educational purposes. It is not a substitute for
professional medical diagnosis, treatment, or emergency care.
