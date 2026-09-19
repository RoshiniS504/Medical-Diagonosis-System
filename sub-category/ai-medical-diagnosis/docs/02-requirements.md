# 02. Requirements

IDs are permanent once assigned — never renumber. Full mapping to
implementation lives in `17-requirement-traceability.md`.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-001 | A visitor can register a patient account with email, password, and required consent acknowledgement. |
| FR-002 | A registered patient can log in and receive a JWT access token. |
| FR-003 | A patient can log out, invalidating their session client-side and revocable server-side. |
| FR-004 | A patient can view and edit their own profile. |
| FR-005 | A patient can enter symptoms as free text. |
| FR-006 | A patient can enter symptoms via browser speech-to-text (Web Speech API) and must confirm/edit the transcript before submission. |
| FR-007 | The system normalizes free-text symptom input into structured symptom records (name, duration, severity, source, timestamp) without inferring unsupported medical conclusions. |
| FR-008 | The system recommends laboratory tests using a versioned, transparent rule engine — never the ML model — based on structured symptoms. |
| FR-009 | Every test recommendation records the triggering rule ID, version, conditions, and explanation. |
| FR-010 | A patient can enter laboratory results against the recommended tests with unit and reference-range context. |
| FR-011 | The system validates laboratory results (required fields, numeric ranges, data types) before acceptance. |
| FR-012 | The system produces an ML prediction from validated symptoms + lab results via a versioned model pipeline. |
| FR-013 | The prediction response includes a raw probability distinct from a calibrated confidence label. |
| FR-014 | The system classifies uncertainty (CONFIDENT / MODERATE / UNCERTAIN / INSUFFICIENT INFORMATION / HIGH-RISK-REVIEW) and never forces a prediction when information is insufficient. |
| FR-015 | The system generates a SHAP-based local explanation (top positive/negative contributors) for every prediction. |
| FR-016 | The system generates a SHAP-based global explanation of overall feature importance, viewable independent of a single prediction. |
| FR-017 | The system computes a risk level (LOW/MODERATE/HIGH/UNCERTAIN) and a `requires_professional_review` flag from prediction + confidence + uncertainty signals. |
| FR-018 | If configured emergency-warning symptom patterns are detected, the system displays an emergency warning and does not attempt a diagnosis. |
| FR-019 | A patient can converse with a contextual assistant grounded only in the current visit (+ relevant history), which explains prediction/confidence/SHAP/tests but never diagnoses independently, prescribes medication, or claims certainty. |
| FR-020 | Every assessment is persisted as a Visit containing symptoms, tests, labs, prediction, confidence, risk, SHAP, conversation summary, and model version. |
| FR-021 | A patient can browse visit history with date/prediction/risk/confidence filters, search, sorting, and pagination. |
| FR-022 | A patient can compare two visits' symptoms/labs/prediction/confidence/risk without an auto-generated improvement claim. |
| FR-023 | A patient can generate a PDF report for a visit containing all workflow sections and the medical disclaimer. |
| FR-024 | The system enforces that a patient can only access their own visits/symptoms/labs/predictions/reports/conversations. |
| FR-025 | The system records an audit log entry for security-sensitive actions (login, failed login, visit creation, prediction, report generation, profile/account changes, data access). |
| FR-026 | A patient can change their password and request account/data deletion. |
| FR-027 | An evaluator can view an aggregate, patient-data-free project evaluation dashboard (dataset size, metrics, SHAP summary, confidence/prediction distributions, rule-engine activity). |

## Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-001 | Passwords are hashed with Argon2id; plaintext passwords are never stored or logged. |
| NFR-002 | All API communication occurs over HTTPS/TLS in any non-local deployment. |
| NFR-003 | Authorization is enforced server-side on every request regardless of frontend state. |
| NFR-004 | Secrets (JWT secret, DB credentials, API keys) are supplied via environment variables and never committed to source control. |
| NFR-005 | Rate limiting applies to login, registration, password operations, prediction, chat, and report generation. |
| NFR-006 | API error responses never leak stack traces, SQL, file paths, or secrets. |
| NFR-007 | The exact preprocessing pipeline fit during training is reused unmodified at inference time. |
| NFR-008 | Every prediction record captures model name/version, dataset version, feature version, preprocessor version, and confidence-threshold version. |
| NFR-009 | The system is horizontally deployable via Docker containers behind a reverse proxy, with PostgreSQL never directly exposed to the public internet. |
| NFR-010 | Configuration (thresholds, rule set path, model path, CORS, JWT expiry) is externalized, never hardcoded. |
| NFR-011 | The frontend supports 375px (mobile) through 1440px+ (desktop) without horizontal scrolling. |
| NFR-012 | The UI meets basic accessibility expectations: keyboard navigation, labeled inputs, ARIA where needed, and risk communicated by more than color alone. |
| NFR-013 | The system has unit, integration, API, ML, security, and end-to-end test coverage for every module listed in scope. |
| NFR-014 | Database writes for a single visit (symptoms + tests + labs + prediction + confidence + risk + SHAP) are transactional — no partially saved visit state. |
| NFR-015 | ML training runs are reproducible: fixed random seed, recorded package/dataset/preprocessing versions. |
| NFR-016 | The conversational assistant treats all user text as untrusted and is defended against prompt injection and cross-patient context leakage. |

## Traceability

Each FR/NFR maps to: Requirement → Implementation → API → Database →
Frontend → Test, tracked in `17-requirement-traceability.md`. No requirement
is considered complete until every column has an entry.
