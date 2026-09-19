# 03. System Architecture

## Layered architecture

```mermaid
flowchart TD
    U[User] --> FE[Next.js Frontend]
    FE -->|HTTPS| GW[API Gateway / Reverse Proxy]
    GW --> BE[FastAPI Backend]
    subgraph BE[FastAPI Backend]
        AUTH[Authentication Service]
        PAT[Patient Service]
        SYM[Symptom Service]
        RULE[Rule Engine]
        LAB[Laboratory Service]
        PRED[ML Prediction Service]
        SHAP[SHAP Explanation Service]
        CONF[Confidence Service]
        RISK[Risk Service]
        CONV[Conversation Service]
        VIS[Visit Service]
        REP[Report Service]
    end
    BE --> DB[(PostgreSQL)]
    CONV -.->|scoped context only| LLM[Anthropic Claude API]
```

Each service in the backend owns exactly one responsibility and is only
reachable through its route module — no service reaches into another
service's tables directly; cross-service data flows through the Visit
aggregate (see `04-database-design.md`).

## Component responsibilities

| Service | Responsibility | Must never do |
|---|---|---|
| Authentication | Register/login/logout, JWT issuance, password hashing | Store plaintext passwords |
| Patient | Profile CRUD, consent record | Expose another patient's profile |
| Symptom | Text/voice capture, normalization | Infer unsupported medical conclusions |
| Rule Engine | Versioned, transparent test recommendation | Use the ML model to secretly pick tests |
| Laboratory | Structured lab entry + validation | Fabricate lab values |
| ML Prediction | Load model/preprocessor, run inference | Retrain during a request |
| SHAP Explanation | Local + global feature attribution | Claim medical causation |
| Confidence | Map probability → calibrated confidence label | Hardcode thresholds in code |
| Risk | Combine prediction+confidence+uncertainty → risk level | Falsely reassure |
| Conversation | Context-grounded chat via Claude API | Diagnose, prescribe, invent data |
| Visit | Transactional aggregate root for one assessment | Allow partially saved visits |
| Report | ReportLab PDF generation | Omit the disclaimer |

## Assessment sequence (core demonstration flow)

```mermaid
sequenceDiagram
    participant P as Patient (Frontend)
    participant API as FastAPI
    participant Rule as Rule Engine
    participant ML as Prediction Service
    participant SH as SHAP Service
    participant Risk as Risk Service
    participant DB as PostgreSQL

    P->>API: POST /symptoms (text or voice-confirmed)
    API->>Rule: evaluate(structured symptoms)
    Rule-->>API: recommended tests + rule trace
    API-->>P: recommended tests
    P->>API: POST /laboratory (results)
    API->>API: validate results
    API->>ML: predict(symptoms, labs)
    ML-->>API: prediction + probability
    API->>SH: explain(prediction)
    SH-->>API: local SHAP values
    API->>Risk: assess(probability, confidence, completeness)
    Risk-->>API: risk_level + requires_professional_review
    API->>DB: save visit (transaction: symptoms+tests+labs+prediction+SHAP+risk)
    DB-->>API: visit_id
    API-->>P: prediction, confidence, SHAP, risk
```

## Deployment view

```mermaid
flowchart LR
    Internet -->|HTTPS| LB[Reverse Proxy / Load Balancer]
    LB --> FE[Frontend Container]
    LB --> BE[Backend Container]
    BE --> PG[(PostgreSQL Container\nnot publicly exposed)]
    BE -.->|API call, scoped context only| Claude[Anthropic Claude API]
```

Locally this is `docker-compose.yml` (frontend, backend, db). The AWS-ready
target architecture (not deployed) is documented in `15-deployment.md`.

## ML architecture

```
Dataset → Validation → Preprocessing → Train/Val/Test split → Model Training
  → Evaluation → Calibration → Model Registry → Inference → SHAP → Confidence → Risk
```

See `08-ml-methodology.md` for the full pipeline and `11-confidence-risk.md`
for the confidence/risk engines.

## Frontend architecture

Feature-based routing under `frontend/app/`, one route per workflow stage
(`symptoms/`, `tests/`, `laboratory/`, `prediction/`, `explanation/`, `risk/`,
`conversation/`, `visits/`, `visits/compare/`, `reports/`), matching
components under `frontend/components/<feature>/`, and no business logic
inside UI components — API calls go through `lib/api.ts`, validation through
`lib/validation.ts` (Zod schemas mirroring backend Pydantic schemas).

## Backend architecture

`backend/app/api/routes/*.py` (thin HTTP layer) → `backend/app/services/*.py`
(business logic) → `backend/app/models/*.py` (SQLAlchemy ORM) /
`backend/app/ml/*` (training/inference) → PostgreSQL. `backend/app/rules/diagnostic_rules.json`
is the versioned rule set consumed only by the Rule Engine service.

## UML diagrams

Use-case, class, activity, component, and ER diagrams are maintained
alongside the sections they describe (ER in `04-database-design.md`; the
sequence/component/deployment diagrams above satisfy §78's sequence,
component, and deployment requirements). Use-case, class, and activity
diagrams will be added once the corresponding services exist (Phase 5+), so
they reflect real implementation rather than a fictional one (master prompt
§78 explicitly forbids diagrams that don't match the code).
