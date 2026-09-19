# 01. System Overview

## Purpose

An AI-assisted medical diagnostic **decision-support** system for academic
demonstration. It structures the diagnostic workflow — symptoms, rule-based
test recommendation, laboratory results, ML prediction, calibrated
confidence, SHAP explanation, risk assessment, and human-in-the-loop review —
rather than jumping directly from symptoms to a disease label.

The system is **not** an autonomous doctor and does not replace professional
medical judgment. Every output is framed as probabilistic decision-support
information, and uncertain or high-risk cases are explicitly routed to
professional review (see `docs/11-confidence-risk.md`).

## Core workflow

```
Symptoms
  ↓
Rule-Based Test Recommendation
  ↓
Laboratory Results
  ↓
Data Validation
  ↓
ML Prediction
  ↓
Probability / Calibrated Confidence
  ↓
SHAP Explanation
  ↓
Uncertainty Assessment
  ↓
Risk Assessment
  ↓
Professional Review Recommendation
  ↓
Contextual Conversational Follow-up
  ↓
Visit History
  ↓
Secure PDF Report
  ↓
Cloud Storage
```

This multi-stage design — separating a transparent, versioned **rule engine**
from a probabilistic **ML model**, and never letting the ML model silently
decide test recommendations — is the project's central design decision (master
prompt §2).

## Technology stack and justification

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js + TypeScript + Tailwind + shadcn/ui | App Router gives feature-based routing that mirrors the workflow 1:1 (`symptoms/`, `tests/`, `prediction/`...); TypeScript + Zod give end-to-end type safety on clinical-shaped data; shadcn/ui gives accessible, unstyled-by-default primitives suited to a "premium healthcare SaaS" look rather than a generic admin theme. |
| Backend | FastAPI + Pydantic + SQLAlchemy + Alembic | Async-capable, OpenAPI docs generated for free (needed for academic documentation), Pydantic schemas double as the request/response contract and validation layer, Alembic gives reviewable, versioned migrations. |
| Database | PostgreSQL | Strong relational integrity for a domain built entirely from foreign-keyed clinical records (visits → symptoms → labs → predictions); transactional guarantees needed for §9 (no partially saved visits); native JSON columns for SHAP payloads without a second datastore. |
| Auth | JWT + Argon2id | Argon2id is the current password-hashing best practice (memory-hard, resistant to GPU cracking); stateless JWT access tokens keep the API layer simple while ownership checks are still enforced server-side per request (§11). |
| ML | scikit-learn + SHAP + joblib | Scikit-learn covers Logistic Regression / Random Forest / Gradient Boosting with a consistent `Pipeline` API so preprocessing is guaranteed identical between training and inference (§31); SHAP is the standard model-agnostic explainability library with both local (per-prediction) and global (per-model) explanations; joblib is the standard artifact serializer for scikit-learn pipelines. |
| Conversational assistant | Anthropic Claude API | Real LLM call rather than a fake chat widget, scoped strictly to the current visit's structured context (§40–41), with an injection-resistant system prompt (§42) — never given medical prescribing authority. |
| PDF | ReportLab | Programmatic, template-controlled PDF generation suitable for a fixed, auditable report structure (§47) with no external rendering service. |
| Testing | Pytest + Playwright | Pytest for backend unit/integration/ML tests; Playwright for the full registration→report end-to-end flow (§73) across a real browser. |
| Deployment | Docker + Docker Compose, AWS-ready architecture | Reproducible local environment; architecture documented for AWS (ALB → ECS/Fargate-style containers → RDS Postgres in a private subnet) without provisioning real cloud resources, per the user's explicit scope decision. |

## What this system is not (out of scope)

Medical image/X-ray/MRI/CT diagnosis, autonomous treatment, medication
prescription or dosage, hospital EHR/insurance/billing integration, and
autonomous emergency diagnosis are explicitly out of scope (master prompt §3).

## Related documents

Requirements: `02-requirements.md` · Architecture: `03-architecture.md` ·
Database: `04-database-design.md` · API: `05-api-design.md` · Dataset:
`06-dataset.md` · ML methodology: `08-ml-methodology.md` · XAI:
`10-xai-methodology.md` · Confidence/risk: `11-confidence-risk.md` ·
Security: `12-security.md` · Privacy: `13-privacy.md`.
