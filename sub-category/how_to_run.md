# Quick-Start Guide: AI Medical Diagnosis System

Concise summary guide for running and verifying the **AI Medical Diagnosis Decision-Support System** (Heart Disease, Diabetes, Parkinson's).

---

## 1. Quick Prerequisites

- **Option A (Recommended)**: [Docker Desktop](https://www.docker.com/) installed and running.
- **Option B (Native)**: Python 3.10+, Node.js 18+, PostgreSQL 16 server, and `ffmpeg` (required for Parkinson's audio features).

---

## 2. Option A: Run via Docker Compose (Recommended)

### Step 1: Environment Setup
```bash
cp .env.example .env
```

Optionally set `ANTHROPIC_API_KEY` in `.env` to enable the conversational
assistant (`POST /api/v1/conversation/{visit_id}/messages`) — without it,
that one endpoint fails closed with `503 CONVERSATION_NOT_CONFIGURED`;
every other feature works regardless.

### Step 2: Build & Start Services
```bash
docker-compose up --build
```
- **Frontend**: [http://localhost:3000](http://localhost:3000)
- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

### Step 3: Train Machine Learning Models (Required)
*Prediction APIs return `503` until models are trained.* Run inside the backend container:
```bash
docker-compose exec backend python -m app.ml.training.train_heart_disease
docker-compose exec backend python -m app.ml.training.train_diabetes
docker-compose exec backend python -m app.ml.training.train_parkinsons
```

### Step 4: Seed Demo Doctors & Appointment Slots (Required for the doctor/booking flow)
*The doctor directory and appointment booking are empty — never fabricated — until this has been run.* Run inside the backend container:
```bash
docker-compose exec backend python -m app.scripts.seed_demo_doctors
```
Prints each demo doctor's login email and the shared demo password. Safe to
re-run — it extends the rolling availability window without duplicating
doctors or already-created slots.

---

## 3. Option B: Run Natively (Local Dev)

### Step 1: Config & Database
1. Copy environment file: `cp .env.example .env`
2. Update `DATABASE_URL` in `.env` to match your local PostgreSQL credentials.

### Step 2: Backend & Migrations
```bash
cd backend
python -m venv venv

# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
```

### Step 3: Train ML Models
```bash
python -m app.ml.training.train_heart_disease
python -m app.ml.training.train_diabetes
python -m app.ml.training.train_parkinsons
```

### Step 3b: Seed Demo Doctors & Appointment Slots (Required for the doctor/booking flow)
```bash
python -m app.scripts.seed_demo_doctors
```
Prints each demo doctor's login email and the shared demo password. Safe to
re-run — it extends the rolling availability window without duplicating
doctors or already-created slots.

### Step 4: Start Backend API
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 5: Start Frontend App (Separate Terminal)
```bash
cd frontend
npm install
npm run dev
```

---

## 4. Verification & Testing

### Run Pytest Suite
```bash
cd backend
pytest -v
```

### API Liveness Check
```bash
curl http://localhost:8000/health
# Response: {"status": "ok", "database": "ok"}
```

### Complete End-to-End Test Workflow
1. Open [http://localhost:3000](http://localhost:3000).
2. Register/Login a patient account.
3. Create a Visit and select condition (**Heart Disease**, **Diabetes**, or **Parkinson's**).
4. Enter symptoms -> view rule-recommended tests.
5. Submit lab data or record voice sample (for Parkinson's).
6. View ML Prediction, calibrated confidence score, SHAP explanation graph, and risk assessment.
7. Ask the conversational assistant a question about the visit (requires `ANTHROPIC_API_KEY`).
8. On a high-risk result, follow the suggested-specialist escalation into the doctor directory and book an appointment with one of the seeded demo doctors (Step 3b/4 above).
9. Log in separately as one of the seeded doctors (same login form, any of the printed demo emails + the shared demo password) and review the booked case, add consultation notes, and request an additional test.
