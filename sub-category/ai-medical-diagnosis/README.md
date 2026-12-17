# AI Medical Diagnosis Decision-Support System

An academic web application that organizes patient-reported symptoms,
laboratory results, and voice data into an explainable decision-support
workflow for heart disease, diabetes, and Parkinson's disease. It supports
clinical review and is not a substitute for professional medical care.

## Features

- Patient accounts, profiles, and audit logging.
- Symptom capture, rule-based test recommendations, and Ollama-generated
  follow-up questions with safety checks and deterministic fallbacks.
- Laboratory result entry and voice-acoustic feature analysis.
- Condition-specific ML training and inference pipelines, calibrated
  confidence, SHAP explanations, and risk summaries.
- Context-aware conversation, visit history, and generated PDF reports.

## Technology and architecture

| Area | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| AI and ML | Ollama (local LLM), scikit-learn, SHAP |
| Cloud architecture | AWS Application Load Balancer, ECS/Fargate, private RDS PostgreSQL |
| Local deployment | Docker Compose |

Ollama supports local language-model features such as symptom follow-up and
context-aware conversation. The AWS-oriented architecture describes a
container-based cloud deployment with managed PostgreSQL.

## Workflow

Symptoms -> Test recommendations -> Laboratory results or voice sample ->
ML prediction and confidence -> SHAP explanation and risk summary ->
Conversation, visit history, and PDF report.

## Run locally

Create a `.env` file from `.env.example`, configure the required environment
variables, then start the services:

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API documentation: http://localhost:8000/docs

See [`docs/`](docs/) for architecture, API, privacy, and user documentation.

## Medical disclaimer

This system provides educational decision-support information. It does not
provide a medical diagnosis or replace advice from a qualified healthcare
professional.
