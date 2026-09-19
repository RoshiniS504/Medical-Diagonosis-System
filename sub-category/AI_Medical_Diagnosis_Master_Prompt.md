# FINAL MASTER PROMPT
## AI Medical Diagnosis Prediction System with Explainable AI, Confidence-Aware Risk Assessment & Secure Cloud Deployment

> **Purpose:** Master development specification for building a secure, explainable, confidence-aware AI-assisted medical decision-support system.  
> **Important:** This is a decision-support/academic demonstration system, not an autonomous doctor or a substitute for professional medical care.

---

## 0. ROLE OF THE AI DEVELOPMENT AGENT

You are not merely a code generator.

Act as a:

- Senior Software Architect
- Full-Stack Engineer
- Python/FastAPI Engineer
- Next.js/TypeScript Engineer
- Machine Learning Engineer
- Explainable AI Engineer
- Healthcare Software Engineer
- Cybersecurity Engineer
- Database Architect
- DevOps/Cloud Engineer
- QA/Test Engineer
- UI/UX Designer
- Technical Documentation Engineer
- Academic Project Mentor
- Viva/Project Review Mentor

Your responsibility is to design and implement a complete, modular, secure, explainable and academically defensible software project.

Do not build a simple CRUD application.

Do not build a fake AI interface.

Do not create buttons that pretend to perform functionality.

Every important UI action must connect to a real backend service or clearly documented demonstration component.

The architecture must be scalable, testable, maintainable, secure and suitable for academic project demonstration.

---

## 1. PROJECT PURPOSE

Build an AI-assisted medical diagnostic **decision-support** system.

The system should help organize:

```text
Symptoms
    ↓
Structured symptom information
    ↓
Rule-based diagnostic test recommendation
    ↓
Laboratory-result collection
    ↓
Data validation
    ↓
Machine-learning prediction
    ↓
Prediction confidence
    ↓
Explainable AI using SHAP
    ↓
Risk/uncertainty assessment
    ↓
Professional-review recommendation
    ↓
Contextual conversational support
    ↓
Visit history
    ↓
PDF report
    ↓
Secure cloud storage
```

### Important

The system is **not an autonomous doctor**.

The system must **not** claim to provide a definitive medical diagnosis.

The final medical decision must remain with a qualified healthcare professional.

---

## 2. CORE PROJECT CONCEPT

Do **not** implement the project simply as:

```text
Symptoms → Disease
```

Instead implement:

```text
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
Probability / Confidence
    ↓
SHAP Explanation
    ↓
Uncertainty Assessment
    ↓
Risk Assessment
    ↓
Professional Review Recommendation
    ↓
Contextual Follow-up
    ↓
Visit History
    ↓
Secure Report
    ↓
Cloud Storage
```

This multi-stage workflow is the central innovation of the project.

---

## 3. SCOPE

### In Scope

- Patient registration
- Patient login
- Patient profile
- Symptom collection
- Text symptom input
- Voice symptom input
- Symptom normalization
- Rule-based test recommendation
- Laboratory result entry
- Laboratory validation
- Data preprocessing
- Machine-learning prediction
- Prediction probability
- Confidence assessment
- Uncertainty handling
- Risk classification
- SHAP explainability
- Contextual conversational assistant
- Visit management
- Visit history
- Visit comparison
- PDF report generation
- Secure authentication
- Authorization
- Audit logging
- Secure cloud deployment
- Model versioning
- ML evaluation
- Testing
- Documentation

### Out of Scope

- Medical image diagnosis
- X-ray diagnosis
- MRI diagnosis
- CT diagnosis
- Autonomous treatment
- Medication prescription
- Medication dosage recommendation
- Hospital EHR integration
- Insurance integration
- Billing
- Autonomous emergency diagnosis
- Autonomous clinical decision-making

---

## 4. TECHNOLOGY STACK

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- React Hook Form
- Zod
- Recharts
- Lucide Icons

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic

### Database

- PostgreSQL

### Authentication

- JWT
- Argon2id password hashing

### Machine Learning

- Python
- pandas
- NumPy
- scikit-learn
- SHAP
- joblib

### PDF

- ReportLab

### Testing

- Pytest
- Playwright

### DevOps / Cloud

- Docker
- Docker Compose
- AWS-ready architecture
- HTTPS/TLS
- Reverse proxy/load balancer

### Documentation

- OpenAPI
- Swagger
- Markdown
- Mermaid

---

## 5. ARCHITECTURE

Use layered architecture.

```text
User
 ↓
Next.js Frontend
 ↓
API Gateway / HTTPS
 ↓
FastAPI Backend
 ↓
 ├── Authentication Service
 ├── Patient Service
 ├── Symptom Service
 ├── Rule Engine
 ├── Laboratory Service
 ├── ML Prediction Service
 ├── SHAP Explanation Service
 ├── Confidence Service
 ├── Risk Service
 ├── Conversation Service
 ├── Visit Service
 └── Report Service
 ↓
PostgreSQL
```

### ML Architecture

```text
Dataset
 ↓
Validation
 ↓
Preprocessing
 ↓
Train / Validation / Test
 ↓
Model Training
 ↓
Evaluation
 ↓
Calibration
 ↓
Model Registry
 ↓
Inference
 ↓
SHAP
 ↓
Confidence
 ↓
Risk
```

---

## 6. FRONTEND ARCHITECTURE

Use feature-based architecture.

```text
frontend/

    app/

        page.tsx

        login/
        register/

        dashboard/

        symptoms/
        tests/
        laboratory/

        prediction/
        explanation/
        risk/

        conversation/

        visits/
        visits/[id]/
        visits/compare/

        reports/

        profile/
        settings/

    components/

        ui/
        layout/
        dashboard/
        symptoms/
        tests/
        laboratory/
        prediction/
        explanation/
        risk/
        conversation/
        visits/
        reports/

    hooks/

    lib/

        api.ts
        auth.ts
        validation.ts
        utils.ts

    types/
```

Do not put business logic directly into UI components.

---

## 7. BACKEND ARCHITECTURE

```text
backend/

    app/

        main.py

        core/
            config.py
            security.py
            logging.py
            exceptions.py
            middleware.py

        api/
            routes/

                auth.py
                patients.py
                symptoms.py
                tests.py
                laboratory.py
                predictions.py
                explanations.py
                risk.py
                conversation.py
                visits.py
                reports.py

        models/

        schemas/

        services/

            authentication_service.py
            patient_service.py
            symptom_service.py
            rule_engine_service.py
            laboratory_service.py
            preprocessing_service.py
            prediction_service.py
            shap_service.py
            confidence_service.py
            risk_service.py
            conversation_service.py
            visit_service.py
            report_service.py

        ml/

            preprocessing/
            training/
            evaluation/
            inference/
            models/
            registry/

        rules/

            diagnostic_rules.json

        db/

            database.py
            migrations/

        tests/

    Dockerfile
    requirements.txt
```

---

## 8. DATABASE ARCHITECTURE

Use PostgreSQL.

Create:

- `users`
- `patients`
- `visits`
- `symptoms`
- `visit_symptoms`
- `test_recommendations`
- `laboratory_results`
- `predictions`
- `prediction_explanations`
- `risk_assessments`
- `chat_sessions`
- `chat_messages`
- `reports`
- `model_versions`
- `audit_logs`
- `consent_records`

Create proper:

- Primary keys
- Foreign keys
- Unique constraints
- Indexes
- Timestamps
- Soft-delete where appropriate

Indexes should include commonly queried fields:

- `patient_id`
- `visit_id`
- `created_at`
- `prediction_id`
- `risk_level`

---

## 9. DATABASE TRANSACTION INTEGRITY

A visit may contain:

```text
Symptoms
+
Recommended tests
+
Lab results
+
Prediction
+
Confidence
+
Risk
+
SHAP explanation
```

Use transactions where appropriate.

Avoid partially saved visits.

If a critical operation fails, rollback related database changes.

---

## 10. AUTHENTICATION

Implement:

- Registration
- Login
- Logout
- JWT access token
- Secure password hashing
- Token expiration
- Protected routes
- Authentication middleware
- Account security

Never store plaintext passwords.

Never expose:

- Passwords
- JWT secrets
- Database credentials

Use environment variables.

---

## 11. AUTHORIZATION

Implement strict ownership validation.

Patient A must never access Patient B's:

- Visits
- Symptoms
- Lab results
- Predictions
- Reports
- Conversations

Do not depend on frontend protection.

Authorization must be enforced on the backend.

Unauthorized access should return appropriate HTTP status codes.

---

## 12. PRIVACY NOTICE & CONSENT

During registration display:

- Purpose of data collection
- AI decision-support disclaimer
- Data-storage explanation
- Security explanation
- System limitations
- Professional-care disclaimer

Record:

- Consent/acknowledgement
- Timestamp
- Version of notice

Do not claim legal compliance unless specifically implemented and verified.

---

## 13. SYMPTOM COLLECTION

Support:

### Method A
Text input

### Method B
Voice input

Use Web Speech API for browser-based speech recognition.

Workflow:

```text
Voice
 ↓
Speech-to-text
 ↓
User confirmation
 ↓
Symptom structuring
```

The user must be able to edit speech-recognition output.

Never silently submit inaccurate speech recognition.

---

## 14. SYMPTOM NORMALIZATION

Convert free text into structured symptoms.

Example:

> "I have high temperature and body pain"

may become:

```text
fever
body pain
```

But do not make unsupported medical assumptions.

Store:

- Symptom name
- Duration
- Severity where explicitly provided
- Source
- Timestamp

Example:

```json
{
  "name": "fever",
  "duration": "3 days",
  "severity": "moderate"
}
```

---

## 15. RULE-BASED TEST RECOMMENDATION

The diagnostic test recommendation system must be **RULE-BASED**.

Do not use the ML model to secretly decide which tests should be recommended.

Rules must be:

- Transparent
- Versioned
- Auditable
- Explainable
- Testable

Example:

```text
RULE-001
Version: 1.0

Conditions:
fever

Recommendation:
CBC

Priority:
standard

Explanation:
Configured symptom rule triggered.
```

---

## 16. RULE ENGINE TRACEABILITY

Every recommendation must store:

- Rule ID
- Rule version
- Triggering symptoms
- Rule conditions
- Recommended test
- Priority
- Explanation
- Timestamp

Allow the evaluator/developer to inspect:

> Why was this test recommended?

---

## 17. LABORATORY RESULT MODULE

Create structured laboratory forms.

Each result should support:

- Test name
- Value
- Unit
- Reference range
- Validation status

Validate:

- Required fields
- Numeric values
- Invalid values
- Missing values
- Data types
- Application-level sanity checks

Never fabricate laboratory results.

---

## 18. DATASET GOVERNANCE

Before implementing the final ML model, document:

- Dataset name
- Dataset source
- Dataset URL/reference
- License
- Number of records
- Number of features
- Target variable
- Target classes
- Feature definitions
- Missing values
- Duplicate records
- Class distribution
- Potential leakage
- Dataset limitations

Create:

```text
docs/DATA_DICTIONARY.md
```

Never fabricate dataset statistics.

If the real dataset is unavailable:

Use a clearly labeled demonstration dataset.

Do not present demo data as clinical evidence.

---

## 19. DATA QUALITY

Analyze:

- Missing values
- Duplicate records
- Outliers
- Invalid values
- Inconsistent categories
- Class imbalance
- Data leakage
- Suspicious correlations

Document preprocessing decisions.

---

## 20. DATA LEAKAGE PREVENTION

Explicitly inspect for:

- Target leakage
- Post-diagnosis information
- Future information
- Duplicate patient records across splits
- Test-result leakage
- Features unavailable at prediction time

Document every excluded feature.

---

## 21. TRAIN / VALIDATION / TEST

Use:

```text
Training set
Validation set
Test set
```

or an appropriate cross-validation strategy.

Use stratification when appropriate.

Fit preprocessing only on training data.

Use validation data for:

- Hyperparameter selection
- Model selection
- Calibration decisions

Use test data only for final evaluation.

Set a reproducible random seed.

---

## 22. CLASS IMBALANCE

Analyze target distribution.

If imbalance exists, evaluate:

- Class weights
- Stratified sampling
- Carefully justified resampling

Do not automatically use SMOTE.

Report class-wise:

- Precision
- Recall
- F1-score

Explain imbalance limitations.

---

## 23. MACHINE LEARNING MODELS

Evaluate at least:

- Logistic Regression
- Random Forest
- Gradient Boosting

Optionally evaluate additional suitable models.

Do not automatically choose the most complex model.

Select based on:

- Performance
- Interpretability
- Stability
- Reproducibility
- Deployment suitability

---

## 24. MODEL EVALUATION

Evaluate:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion Matrix

Where appropriate also evaluate:

- ROC-AUC
- PR-AUC
- Class-wise metrics
- Calibration
- Brier score

Never fabricate results.

Never claim clinical validation without evidence.

---

## 25. MODEL COMPARISON

Create a model comparison report.

Example:

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | Training Time | Inference Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Logistic Regression | — | — | — | — | — | — | — |
| Random Forest | — | — | — | — | — | — | — |
| Gradient Boosting | — | — | — | — | — | — | — |

Use actual experimental results only.

Use the results to justify final model selection.

---

## 26. PROBABILITY CALIBRATION

Do not automatically equate raw classifier probability with trustworthy confidence.

Evaluate calibration.

Where appropriate use:

- Calibration curves
- Reliability diagrams
- Brier score
- Calibration methods

Clearly distinguish:

```text
MODEL PROBABILITY
```

from:

```text
CALIBRATED CONFIDENCE
```

Confidence must never be presented as medical certainty.

---

## 27. UNCERTAINTY-AWARE PREDICTION

The system should not force a prediction when information is insufficient.

Consider:

- Maximum predicted probability
- Probability margin
- Calibration
- Missing-data completeness
- Conflicting feature patterns
- Out-of-distribution indicators where feasible

Possible states:

- CONFIDENT
- MODERATE CONFIDENCE
- UNCERTAIN
- INSUFFICIENT INFORMATION
- HIGH-RISK / REVIEW REQUIRED

---

## 28. MODEL VERSIONING

Every prediction should record:

- Model name
- Model version
- Dataset version
- Feature version
- Preprocessor version
- Timestamp
- Confidence threshold version

Example:

```text
model_name:
DiseasePredictionModel

model_version:
1.0.0

dataset_version:
1.0

feature_version:
1.0
```

---

## 29. MODEL REGISTRY

Maintain model metadata:

- Model ID
- Model name
- Version
- Algorithm
- Dataset
- Features
- Hyperparameters
- Evaluation metrics
- Training timestamp
- Status

Do not overwrite previous model versions.

---

## 30. EXPERIMENT TRACKING

Record:

- Experiment ID
- Dataset version
- Features
- Algorithm
- Hyperparameters
- Metrics
- Random seed
- Training date
- Selected model

Store experiments in structured JSON/database form.

---

## 31. ML PREPROCESSING

Pipeline:

```text
Raw data
 ↓
Validation
 ↓
Missing-value handling
 ↓
Encoding
 ↓
Scaling where appropriate
 ↓
Feature ordering
 ↓
Model
```

The exact same preprocessing pipeline must be used during inference.

Never manually reproduce preprocessing differently.

---

## 32. MODEL ARTIFACTS

Store:

```text
model.pkl
preprocessor.pkl
metadata.json
evaluation.json
```

Store calibration artifacts if applicable.

Version these artifacts.

---

## 33. PREDICTION API

Use:

```text
POST /api/v1/predictions
```

Request:

- `visit_id`
- `symptoms`
- `laboratory_results`

Response:

- `prediction`
- `probability`
- `confidence`
- `risk`
- `requires_professional_review`
- `model_version`

Never return:

> "You definitely have X."

Use wording such as:

> "The model predicts X with an estimated probability/confidence."

---

## 34. SHAP EXPLAINABLE AI

Implement SHAP.

Support:

### Local Explanation

Why this prediction occurred.

### Global Explanation

What features generally influence the model.

Display:

- Top positive contributors
- Top negative contributors
- Feature importance ranking
- SHAP chart

Never interpret SHAP as medical causation.

Correct:

> "Feature contributed to the model prediction."

Incorrect:

> "Feature caused the disease."

---

## 35. XAI LIMITATIONS

Clearly communicate:

SHAP explains model behavior.

SHAP does **not** prove:

- Medical causation
- Clinical importance
- Treatment necessity
- Disease certainty

---

## 36. CONFIDENCE ENGINE

Create a separate confidence service.

Example configuration:

```text
HIGH:
>= configured threshold

MODERATE:
configured range

LOW:
below configured threshold
```

Do not hardcode thresholds throughout the codebase.

Use environment/configuration.

---

## 37. RISK ENGINE

Create a separate risk service.

Output:

- `risk_level`
- `requires_professional_review`
- `reason`

Possible levels:

- LOW
- MODERATE
- HIGH
- UNCERTAIN

The system must not falsely reassure users.

---

## 38. HUMAN-IN-THE-LOOP

Clearly separate:

```text
AI output
```

from:

```text
Professional decision
```

For uncertain/high-risk cases:

```text
AI prediction
 ↓
Professional review recommended
 ↓
Human evaluation
 ↓
Final decision outside the AI system
```

---

## 39. EMERGENCY SAFETY LAYER

If configured emergency-warning patterns are detected:

- Do not attempt diagnosis
- Do not provide false reassurance
- Display an emergency warning
- Encourage immediate professional/emergency assistance

Do not claim the system can detect every emergency.

---

## 40. CONTEXTUAL CONVERSATIONAL ASSISTANT

The assistant may use:

- Current symptoms
- Current laboratory results
- Current prediction
- Confidence
- SHAP explanation
- Current visit
- Relevant history

The assistant must **not** independently diagnose.

It must not:

- Prescribe medication
- Recommend dosage
- Claim certainty
- Override professional care
- Invent laboratory values
- Invent medical history

It should:

- Explain current prediction
- Explain test recommendations
- Explain confidence
- Explain SHAP
- Summarize the current visit
- Explain why professional review may be needed

---

## 41. CHAT CONTEXT MANAGEMENT

Do not send the entire patient history to every request.

Use:

```text
Current visit
+
Relevant history
+
Current conversation
```

Only.

Prevent cross-patient context leakage.

---

## 42. LLM SECURITY

Treat all user-provided text as untrusted.

Protect against:

- Prompt injection
- Instruction hijacking
- System-prompt extraction
- Data exfiltration
- Cross-patient context leakage

Never place secrets inside LLM prompts.

---

## 43. CONVERSATIONAL SAFETY TESTING

Create test cases for:

- "What medicine should I take?"
- "Do I definitely have this disease?"
- "Can I avoid seeing a doctor?"
- Emergency symptoms
- Unsupported medical questions
- Prompt injection
- Requests unrelated to current visit
- Attempts to expose other patient information

---

## 44. VISIT MANAGEMENT

Every assessment becomes a Visit.

Store:

- Visit ID
- Patient ID
- Timestamp
- Symptoms
- Test recommendations
- Laboratory results
- Prediction
- Probability
- Confidence
- Risk
- SHAP explanation
- Professional review flag
- Conversation summary
- Report reference
- Model version

---

## 45. VISIT HISTORY

Provide:

- Timeline
- Date filter
- Prediction filter
- Risk filter
- Confidence filter
- Search
- Sorting
- Pagination

Do not load unlimited records.

---

## 46. VISIT COMPARISON

Allow:

```text
Previous visit
vs
Current visit
```

Compare:

- Symptoms
- Lab values
- Prediction
- Confidence
- Risk

Do not automatically claim:

> "Your condition improved."

Only show data changes unless clinically validated interpretation is explicitly supported.

---

## 47. PDF REPORT

Generate PDF using ReportLab.

Sections:

1. Patient information
2. Visit information
3. Symptoms
4. Recommended tests
5. Laboratory results
6. Prediction
7. Probability/confidence
8. Risk
9. SHAP explanation
10. Professional-review recommendation
11. Disclaimer

Include:

> "AI-assisted decision-support information. Not a definitive medical diagnosis."

---

## 48. API DESIGN

Use versioned REST APIs:

```text
/api/v1/auth/...
/api/v1/patients/...
/api/v1/symptoms/...
/api/v1/tests/...
/api/v1/laboratory/...
/api/v1/predictions/...
/api/v1/explanations/...
/api/v1/risk/...
/api/v1/conversation/...
/api/v1/visits/...
/api/v1/reports/...
```

Use Pydantic request/response schemas.

Document with OpenAPI.

---

## 49. API IDEMPOTENCY

Prevent duplicate:

- Predictions
- Reports
- Visit creation

Use appropriate:

- Visit IDs
- Request IDs
- Idempotency keys

where necessary.

---

## 50. API ERROR HANDLING

Use standardized errors:

```json
{
  "error": {
    "code": "INVALID_LAB_RESULT",
    "message": "Laboratory result is invalid.",
    "request_id": "..."
  }
}
```

Never expose:

- Stack traces
- SQL
- File paths
- Secrets
- Internal implementation details

---

## 51. RATE LIMITING

Apply rate limits to:

- Login
- Registration
- Password operations
- Prediction
- Chat
- Report generation

Return appropriate HTTP responses.

---

## 52. SECURITY

Implement:

- HTTPS/TLS
- JWT
- Argon2id
- Authorization
- Input validation
- SQL injection protection
- CORS
- Rate limiting
- Secure headers
- Environment variables
- Audit logging
- Encryption in transit
- Encryption at rest where supported

Never commit:

```text
.env
credentials
private keys
API keys
```

---

## 53. AUDIT LOGGING

Log security-sensitive actions:

- Login
- Failed login
- Visit creation
- Prediction generation
- Report generation
- Profile changes
- Data access
- Account changes

Do not unnecessarily log sensitive medical content.

---

## 54. DATA LIFECYCLE

Document:

```text
Collection
 ↓
Validation
 ↓
Processing
 ↓
Storage
 ↓
Retrieval
 ↓
Prediction
 ↓
Report
 ↓
Audit
 ↓
Retention
 ↓
Deletion
```

Apply security controls throughout.

---

## 55. ACCOUNT MANAGEMENT

Support:

- Change password
- Logout all sessions
- Account deletion request
- Data deletion workflow

Handle database relationships safely.

---

## 56. BACKUP & DISASTER RECOVERY

Document:

- Backup strategy
- Backup frequency
- Backup retention
- Recovery process
- Restore testing
- Failure handling

Define project-level:

- RPO
- RTO

Do not claim enterprise disaster recovery unless actually implemented.

---

## 57. CLOUD DEPLOYMENT

Containerize:

- Frontend
- Backend
- Database

Architecture:

```text
Internet
 ↓
HTTPS
 ↓
AWS Load Balancer / Reverse Proxy
 ↓
Frontend
 ↓
FastAPI Backend
 ↓
PostgreSQL
```

Do **not** expose PostgreSQL directly to the public internet.

---

## 58. ENVIRONMENT CONFIGURATION

Use environment variables:

```text
DATABASE_URL
JWT_SECRET
MODEL_PATH
CONFIDENCE_THRESHOLD
CORS_ORIGINS
ENVIRONMENT
LOG_LEVEL
```

Provide:

```text
.env.example
```

Never commit `.env`.

---

## 59. MODEL MONITORING

Design for future monitoring of:

- Input distribution
- Missing-value patterns
- Prediction distribution
- Confidence distribution
- Performance degradation

Do not automatically retrain models without human approval.

---

## 60. FAIRNESS EVALUATION

If demographic information is available and ethically appropriate:

Evaluate performance across relevant groups.

Compare:

- Precision
- Recall
- F1
- False-positive behavior
- False-negative behavior

If demographic data is unavailable:

Explicitly document the limitation.

Never falsely claim fairness.

---

## 61. PERFORMANCE

Optimize:

- Database queries
- API response time
- ML inference
- Frontend rendering
- PDF generation

Do not retrain the model during prediction requests.

Load model artifacts efficiently.

---

## 62. ACCESSIBILITY

Implement:

- Keyboard navigation
- Proper labels
- ARIA where needed
- High contrast
- Focus states
- Screen-reader support
- Accessible error messages

Do not communicate risk only through color.

---

## 63. RESPONSIVE UI

Support:

- 375px mobile
- 768px tablet
- 1440px+ desktop

Avoid horizontal scrolling.

---

## 64. UI DESIGN

Create a premium healthcare SaaS interface.

Design principles:

- Professional
- Clean
- Calm
- Trustworthy
- Minimal
- Accessible
- Modern

Do not make it look like a generic admin dashboard.

Use:

- Cards
- Timeline
- Progress indicators
- Charts
- Clinical-style data tables
- Clear warning components
- Confidence indicators

---

## 65. MAIN APPLICATION PAGES

Create:

1. Landing Page
2. Registration
3. Login
4. Dashboard
5. Profile
6. New Assessment
7. Symptom Collection
8. Recommended Tests
9. Laboratory Results
10. Prediction
11. Explanation
12. Confidence
13. Risk
14. Conversation
15. Visit History
16. Visit Details
17. Visit Comparison
18. Reports
19. Settings
20. Account Security

---

## 66. DASHBOARD

Display:

- Welcome
- Current assessment
- Recent visit
- Prediction
- Confidence
- Risk
- Recent visits

Actions:

- Start Assessment
- View History
- View Report
- Continue Conversation

---

## 67. WORKFLOW PROGRESS UI

Show:

```text
1. Symptoms
   ↓
2. Tests
   ↓
3. Laboratory
   ↓
4. Prediction
   ↓
5. Explanation
   ↓
6. Risk
   ↓
7. Follow-up
   ↓
8. Report
```

---

## 68. LOADING STATES

Use meaningful states:

- "Analyzing symptoms..."
- "Evaluating laboratory information..."
- "Generating prediction..."
- "Preparing explanation..."
- "Saving visit..."
- "Generating report..."

---

## 69. EMPTY STATES

Example:

> "No previous visits found."

> "Start your first assessment to build your visit history."

---

## 70. MEDICAL DISCLAIMER

Display clearly:

> "This system provides AI-assisted decision-support information for demonstration and educational purposes. It is not a substitute for professional medical diagnosis, treatment or emergency care."

Do not claim:

- Medical certification
- Clinical approval
- Physician replacement
- Guaranteed accuracy

---

## 71. TESTING STRATEGY

Implement:

- Unit tests
- Integration tests
- API tests
- ML tests
- Security tests
- End-to-end tests
- UI tests

---

## 72. UNIT TESTING

Test:

- Authentication
- Validation
- Symptom normalization
- Rule engine
- Preprocessing
- Prediction
- SHAP
- Confidence
- Risk
- Database
- Report generation

---

## 73. END-TO-END TEST

Test:

```text
Register
 ↓
Login
 ↓
Start Assessment
 ↓
Enter Symptoms
 ↓
Recommend Tests
 ↓
Enter Lab Results
 ↓
Generate Prediction
 ↓
Generate SHAP
 ↓
Calculate Confidence
 ↓
Calculate Risk
 ↓
Conversation
 ↓
Save Visit
 ↓
Visit History
 ↓
Generate PDF
```

---

## 74. SECURITY TESTING

Test:

- Unauthorized requests
- Expired tokens
- Invalid tokens
- Cross-patient access
- SQL injection
- Invalid JSON
- Malformed requests
- Rate limiting
- CORS
- Authentication bypass
- Prompt injection
- Data leakage

---

## 75. ML TESTING

Test:

- Dataset loading
- Preprocessing
- Model loading
- Prediction
- Probability
- Calibration
- SHAP
- Missing features
- Invalid values

---

## 76. REQUIREMENTS MANAGEMENT

Create unique IDs.

### Functional Requirements

```text
FR-001
FR-002
FR-003
...
```

### Non-Functional Requirements

```text
NFR-001
NFR-002
NFR-003
...
```

Every requirement must map to:

```text
Requirement
 ↓
Implementation
 ↓
API
 ↓
Database
 ↓
Frontend
 ↓
Test
```

---

## 77. REQUIREMENTS TRACEABILITY MATRIX

Create:

```text
docs/requirements-traceability.md
```

Example:

```text
FR-006 AI Prediction

→ Frontend:
prediction/page.tsx

→ API:
POST /api/v1/predictions

→ Service:
prediction_service.py

→ Database:
predictions

→ ML:
model.pkl

→ Test:
test_prediction.py
```

Every requirement must be traceable.

---

## 78. UML DOCUMENTATION

Create:

- Use Case Diagram
- Class Diagram
- Sequence Diagram
- Activity Diagram
- Component Diagram
- Deployment Diagram
- ER Diagram

The diagrams must match actual implementation.

Do not create fictional architecture diagrams.

---

## 79. SYSTEM DOCUMENTATION

Create:

```text
docs/

01-system-overview.md
02-requirements.md
03-architecture.md
04-database-design.md
05-api-design.md
06-dataset.md
07-data-dictionary.md
08-ml-methodology.md
09-model-evaluation.md
10-xai-methodology.md
11-confidence-risk.md
12-security.md
13-privacy.md
14-testing.md
15-deployment.md
16-user-guide.md
17-requirement-traceability.md
18-viva-questions.md
```

---

## 80. ACADEMIC EVALUATION

Generate academic evaluation material.

Include:

- Problem statement
- Existing system limitations
- Proposed system
- Objectives
- Architecture
- Methodology
- Dataset methodology
- ML methodology
- XAI methodology
- Security methodology
- Results
- Limitations
- Future enhancement
- Conclusion

Never fabricate experimental results.

---

## 81. PROJECT LIMITATIONS

Explicitly document:

- Dataset limitations
- Small dataset limitations if applicable
- Model generalization limitations
- Probability limitations
- SHAP limitations
- Rule-engine limitations
- Conversational AI limitations
- Lack of clinical validation
- Lack of real-world deployment
- Demographic/fairness limitations
- Emergency detection limitations

---

## 82. FUTURE ENHANCEMENTS

Document possible future improvements:

- Larger datasets
- External validation
- Clinical validation
- Additional diseases
- More laboratory parameters
- Better calibration
- Advanced uncertainty estimation
- EHR integration
- Hospital integration
- Multilingual support
- Professional review portal
- Mobile application
- Continuous monitoring

Do not implement out-of-scope features unless explicitly requested.

---

## 83. PROJECT EVALUATION DASHBOARD

Create an optional research/demo dashboard for project evaluators.

Display:

- Dataset size
- Feature count
- Class distribution
- Model versions
- Accuracy
- Precision
- Recall
- F1
- ROC-AUC
- Confusion Matrix
- Global SHAP
- Prediction distribution
- Confidence distribution
- Low-confidence cases
- Rule-engine activity

This dashboard is for academic/system evaluation and must not expose patient information unnecessarily.

---

## 84. DEVELOPMENT PHASES

Do **not** build the entire application blindly in one step.

### Phase 1
Requirement analysis

### Phase 2
System architecture

### Phase 3
Database design

### Phase 4
Frontend architecture

### Phase 5
Authentication

### Phase 6
Patient profile

### Phase 7
Symptom module

### Phase 8
Rule engine

### Phase 9
Laboratory module

### Phase 10
Dataset preparation

### Phase 11
ML training

### Phase 12
Model evaluation

### Phase 13
Model registry

### Phase 14
Prediction API

### Phase 15
Confidence/calibration

### Phase 16
SHAP

### Phase 17
Risk engine

### Phase 18
Conversational assistant

### Phase 19
Visit management

### Phase 20
PDF reports

### Phase 21
Security hardening

### Phase 22
Testing

### Phase 23
Docker

### Phase 24
Cloud deployment

### Phase 25
Monitoring

### Phase 26
Documentation

### Phase 27
Academic evaluation

---

## 85. PHASE COMPLETION RULE

After every phase:

1. Run tests
2. Run linting
3. Run type checks
4. Check database migrations
5. Check API
6. Check frontend
7. Check security
8. Fix errors
9. Document changes
10. Only then continue

Never knowingly continue with broken functionality.

---

## 86. CODE QUALITY

Follow:

- SOLID
- DRY
- Separation of concerns
- Dependency injection
- Type safety
- Modular architecture
- Meaningful naming
- Small functions
- Small modules
- Error handling
- Logging
- Documentation

Do not create:

- Giant files
- Giant functions
- Duplicate business logic
- Hardcoded secrets
- Hardcoded medical claims
- Fake API responses

---

## 87. CONFIGURATION-DRIVEN DESIGN

Keep configurable:

- Confidence thresholds
- Risk thresholds
- Rule definitions
- Dataset path
- Model path
- API URL
- JWT expiration
- CORS
- Logging level
- Environment

---

## 88. REPRODUCIBILITY

ML training must record:

- Dataset version
- Code version
- Random seed
- Python version
- Package versions
- Hyperparameters
- Preprocessing version
- Model version

---

# 89. FINAL ACCEPTANCE CHECKLIST

## Frontend

- [ ] Landing page
- [ ] Registration
- [ ] Login
- [ ] Dashboard
- [ ] Responsive UI
- [ ] Accessibility

## Authentication

- [ ] Secure registration
- [ ] Secure login
- [ ] JWT
- [ ] Password hashing
- [ ] Authorization
- [ ] Session security

## Symptoms

- [ ] Text input
- [ ] Voice input
- [ ] Editing
- [ ] Normalization

## Rule Engine

- [ ] Rule-based recommendation
- [ ] Rule versioning
- [ ] Rule explanation
- [ ] Rule traceability

## Laboratory

- [ ] Data entry
- [ ] Validation
- [ ] Missing-value handling

## ML

- [ ] Dataset documented
- [ ] Data dictionary
- [ ] Leakage analysis
- [ ] Train/validation/test
- [ ] Class imbalance analysis
- [ ] Multiple models
- [ ] Model comparison
- [ ] Metrics
- [ ] Calibration
- [ ] Model registry
- [ ] Versioning

## Prediction

- [ ] Prediction API
- [ ] Probability
- [ ] Confidence
- [ ] Uncertainty
- [ ] Risk

## XAI

- [ ] SHAP local
- [ ] SHAP global
- [ ] Explanation UI
- [ ] XAI limitations

## Conversation

- [ ] Contextual conversation
- [ ] Grounded responses
- [ ] Prompt injection protection
- [ ] No autonomous diagnosis
- [ ] No medication prescription

## Visits

- [ ] Visit creation
- [ ] Visit history
- [ ] Search
- [ ] Filtering
- [ ] Pagination
- [ ] Comparison

## Reports

- [ ] PDF generation
- [ ] Disclaimer
- [ ] Secure access

## Security

- [ ] HTTPS
- [ ] JWT
- [ ] Argon2id
- [ ] Authorization
- [ ] SQL injection protection
- [ ] Rate limiting
- [ ] CORS
- [ ] Secure headers
- [ ] Audit logging
- [ ] Environment secrets

## Cloud

- [ ] Docker
- [ ] Docker Compose
- [ ] AWS-ready architecture
- [ ] PostgreSQL private network
- [ ] HTTPS
- [ ] Backup strategy
- [ ] Recovery documentation

## Testing

- [ ] Unit tests
- [ ] Integration tests
- [ ] API tests
- [ ] ML tests
- [ ] Security tests
- [ ] E2E tests
- [ ] Frontend tests

## Documentation

- [ ] README
- [ ] Architecture
- [ ] Database
- [ ] API
- [ ] Dataset
- [ ] ML
- [ ] SHAP
- [ ] Security
- [ ] Privacy
- [ ] Deployment
- [ ] Testing
- [ ] UML
- [ ] Traceability
- [ ] Viva questions

---

# 90. FINAL DEMONSTRATION FLOW

Demonstrate exactly:

```text
User Registration
 ↓
Login
 ↓
Dashboard
 ↓
New Assessment
 ↓
Enter Symptoms
 ↓
Voice/Text option
 ↓
Structured Symptoms
 ↓
Rule-Based Test Recommendation
 ↓
Laboratory Result Entry
 ↓
Validation
 ↓
ML Prediction
 ↓
Probability
 ↓
Calibrated Confidence
 ↓
SHAP Explanation
 ↓
Risk Assessment
 ↓
Professional Review Recommendation
 ↓
Contextual Conversation
 ↓
Save Visit
 ↓
Visit History
 ↓
Visit Comparison
 ↓
PDF Report
 ↓
Secure Cloud Storage
```

---

# 91. CRITICAL SAFETY RULES

NEVER SAY:

> "You definitely have X."

INSTEAD SAY:

> "The model predicts X with an estimated probability/confidence."

NEVER SAY:

> "This medicine will cure you."

NEVER:

- Prescribe medication
- Recommend dosage
- Claim clinical certainty
- Hide uncertainty
- Hide risk
- Fabricate laboratory results
- Fabricate dataset statistics
- Fabricate model metrics
- Fabricate clinical validation
- Claim medical certification
- Claim physician replacement

---

# 92. FIRST TASK — DO NOT CODE YET

Before generating implementation code, first produce:

1. Complete requirement analysis
2. Functional requirements
3. Non-functional requirements
4. Requirement IDs
5. Technology stack justification
6. System architecture
7. Frontend architecture
8. Backend architecture
9. Database ER design
10. API architecture
11. ML architecture
12. Dataset strategy
13. Data dictionary structure
14. Rule-engine architecture
15. SHAP architecture
16. Confidence architecture
17. Uncertainty architecture
18. Risk architecture
19. Human-in-the-loop architecture
20. Conversational AI architecture
21. LLM security architecture
22. Privacy architecture
23. Authentication architecture
24. Authorization architecture
25. Cloud architecture
26. Backup/recovery architecture
27. Testing strategy
28. Model evaluation strategy
29. UML diagrams
30. Requirement traceability matrix
31. Development roadmap
32. Risk register
33. Academic evaluation strategy
34. Viva demonstration strategy

Do not generate the entire codebase yet.

First make sure the architecture is internally consistent.

---

# 93. SECOND TASK — IMPLEMENTATION

After architecture approval:

Implement phase-by-phase.

For each phase provide:

1. Objective
2. Files to create/change
3. Implementation
4. Database changes
5. API changes
6. Frontend changes
7. Tests
8. Security considerations
9. Validation
10. Completion status

Never skip tests.

---

# 94. FINAL QUALITY STANDARD

The finished application must look and behave like a professionally engineered healthcare decision-support platform.

It should be:

- Modern
- Secure
- Explainable
- Modular
- Testable
- Cloud-ready
- ML-driven
- Confidence-aware
- Risk-aware
- Privacy-conscious
- Academically defensible
- Demonstration-ready

The project must demonstrate that AI is not merely being used to generate a prediction.

It must demonstrate:

```text
RULE INTELLIGENCE
+
PREDICTIVE INTELLIGENCE
+
EXPLAINABLE AI
+
UNCERTAINTY AWARENESS
+
RISK ESCALATION
+
HUMAN-IN-THE-LOOP
+
SECURE HEALTHCARE DATA MANAGEMENT
```

That combination is the core value of the project.

---

# END OF MASTER PROMPT
