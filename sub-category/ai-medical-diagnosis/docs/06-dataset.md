# 06. Dataset Governance

Per master prompt §18, this is documented before any final model is
trained. Nothing below is fabricated; statistics marked "TBD" are filled in
by actually running each condition's training script from `backend/`
(`backend/app/ml/README.md`) — never estimated in advance. Multi-disease
expansion: three user-supplied datasets, committed to the repo at
`backend/app/ml/datasets/{condition}/`, one per condition_type. Only
**heart_disease** is wired into the running system so far; diabetes and
parkinsons are documented here ahead of Sub-phases B/C so "placed" is never
confused with "usable" (see `PROGRESS.md`).

## heart_disease — `backend/app/ml/datasets/heart_disease/heart.csv`

- **Name**: Heart Failure Prediction Dataset
- **Source**: Kaggle (fedesoriano) — a combined, de-identified 5-database
  heart disease dataset (Cleveland, Hungarian, Switzerland, Long Beach VA,
  and the Statlog Heart dataset), commonly redistributed for ML education.
  User-supplied file, not fetched over the network.
- **Records**: 918. **Features**: 11 predictive attributes + 1 target
  (`HeartDisease`, already binary: 0 = no disease, 1 = disease present — no
  binarization step needed, unlike a raw multi-class source).
- **Verified data-quality quirk** (checked directly against the file with
  `awk`, not assumed): `Cholesterol` is `0` for 172 of 918 rows and
  `RestingBP` is `0` for 1 row — physiologically impossible values that are
  this file's own encoding for "not measured." `dataset_heart_disease.py`
  converts these to missing on load so the imputer, not the model, handles
  them, rather than training on a fabricated "cholesterol of zero." Also
  verified: 0 exact duplicate rows.
- **License**: Kaggle community dataset; no formal license file bundled
  with the CSV. Used here for academic demonstration only, consistent with
  the master prompt's framing of this whole system as non-clinical.
- **Categorical codes verified against the file directly** (`cut`/`sort`/
  `uniq` over each column, not assumed): `Sex` ∈ {M, F}; `ChestPainType` ∈
  {TA, ATA, NAP, ASY}; `RestingECG` ∈ {Normal, ST, LVH}; `ExerciseAngina` ∈
  {Y, N}; `ST_Slope` ∈ {Up, Flat, Down}.

### Feature-to-workflow mapping (heart_disease)

Unlike this project's earlier design (built around the raw UCI
`processed.cleveland.data` file, which has no clean `ChestPainType`/`ST_Slope`
equivalent), every one of this dataset's 11 features is now derivable from
the symptom → rule-based test → lab workflow — there is no structurally
permanent gap:

| Dataset field | Workflow role |
|---|---|
| `ExerciseAngina` | Patient-reported **symptom** ("exercise induced angina") |
| `ChestPainType`, `RestingECG`, `ST_Slope` | Clinician/lab-entered **categorical readings**, same pattern as an ECG result — not patient self-diagnosis |
| `RestingBP`, `Cholesterol`, `FastingBS`, `MaxHR`, `Oldpeak` | **Laboratory / diagnostic results** entered after rule-based test recommendation |
| `Age`, `Sex` | Patient profile attributes |
| `HeartDisease` | ML prediction label |

### Governance checklist (filled in once `train_heart_disease.py` runs)

- [ ] Exact record count and feature count confirmed from the loaded CSV
- [ ] Missing-value count per column (post zero-as-missing correction)
- [ ] Duplicate-record count
- [ ] Class distribution (count and % per class)
- [ ] Potential leakage review (see `08-ml-methodology.md`)
- [ ] Dataset limitations documented in `19-risk-register.md` and
      `docs/09-model-evaluation.md`

### Limitations (known in advance, independent of exact statistics)

- Combined from 5 separate historical cohorts (1980s–90s era for several of
  them); not representative of a modern, diverse patient population.
- No external/prospective validation — retrospective, offline evaluation only.
- `Cholesterol`/`RestingBP` missingness (172/918 and 1/918 rows) is
  concentrated in specific source sub-cohorts, not randomly distributed —
  a fairness/generalization caveat, not just a raw missing-value count.
- This is a demonstration dataset, not clinical evidence for heart disease
  diagnosis (§18).

## diabetes — `backend/app/ml/datasets/diabetes/diabetes.csv` (wired — Sub-phase B)

- **Name**: Pima Indians Diabetes Database. **Records**: 768. **Features**:
  8 (Pregnancies, Glucose, BloodPressure, SkinThickness, Insulin, BMI,
  DiabetesPedigreeFunction, Age) + binary `Outcome`.
- **Verified data-quality quirk**: `0` is a known missing-value sentinel in
  this dataset for `Glucose` (5 rows), `BloodPressure` (35 rows),
  `SkinThickness` (227 rows — 29.6%), and `Insulin` (374 rows — **48.8%**).
  `Outcome` distribution: 500 negative, 268 positive.
- **Population caveat**: exclusively adult female Pima Indian heritage
  patients — not representative of the general population; the diabetes
  prediction feature explicitly documents this, never implying general
  applicability.

### Feature-to-workflow mapping (diabetes)

All 8 features are derivable, same as heart_disease's reworked design — 7
via lab entry, 1 (`Age`) via patient profile. No symptom maps directly onto
a model feature (unlike heart_disease's `ExerciseAngina`) — symptoms only
drive which lab tests get recommended:

| Dataset field | Workflow role |
|---|---|
| `Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, `BMI`, `DiabetesPedigreeFunction`, `Pregnancies` | **Laboratory / diagnostic results** entered after rule-based test recommendation |
| `Age` | Patient profile attribute |
| `Outcome` | ML prediction label |

Rule set (`app/rules/diabetes/diagnostic_rules.json`, RULE-D01..D07) covers
8 real, self-reportable diabetes symptoms (excessive thirst, frequent
urination, increased hunger, unexplained weight loss, fatigue, blurred
vision, slow-healing sores, numbness/tingling) — none asserted as
diagnostic on their own, only as triggers for lab-test recommendation
(master prompt §15).

### Limitation: no diabetes-specific emergency detection

`app/rules/emergency_patterns.json` (shared across conditions) currently
only covers heart-disease-relevant patterns (severe chest pain, severe
shortness of breath). Diabetic emergencies (e.g. diabetic ketoacidosis,
severe hypoglycemia) are **not** covered — adding plausible-sounding but
clinically-unvalidated thresholds for those would be a worse choice than
this explicit, documented gap (§39's own limitation clause; also recorded
in `19-risk-register.md`).

## parkinsons — `backend/app/ml/datasets/parkinsons/parkinsons.csv` (wired — Sub-phase C)

- **Name**: Oxford Parkinson's Disease Detection Dataset (Little et al.).
  **Records**: 195 (**31 subjects**, multiple voice recordings each — **not**
  195 independent people; `name` encodes this as `phon_R01_S<subject>_<recording>`,
  e.g. `phon_R01_S01_1`, `phon_R01_S01_2`, ...). **Features**: 22 voice-acoustic
  measures (fundamental-frequency statistics, jitter/shimmer variants,
  NHR/HNR, and four nonlinear-dynamics measures: RPDE, DFA, spread1/spread2,
  D2, PPE) + binary `status`. Distribution: 147 Parkinson's, 48 healthy.
  Unlike heart_disease/diabetes, this dataset is complete — no missing
  values, no zero-as-missing sentinel quirk.
- **Real statistical caveat, handled, not just noted**: `train_parkinsons.py`
  uses `GroupShuffleSplit` grouped by the subject id parsed from `name`
  (`dataset_parkinsons.py::extract_subject_group`), so no subject's voice
  appears in more than one of train/validation/test — a plain stratified
  row split (used for the other two conditions) would leak a subject's
  voice characteristics across the split.
- **Fundamentally different from the other two conditions**: not
  symptom/lab data at all — every feature comes from a sustained-vowel
  audio recording (`POST /api/v1/voice-samples`, not `/api/v1/laboratory`).
  `app/ml/inference/voice_feature_extraction.py` computes 18 of the 22
  features honestly with established libraries (`praat-parselmouth` for
  16 classical F0/jitter/shimmer/HNR measures, `nolds` for DFA and
  correlation dimension D2) and **explicitly does not implement RPDE,
  spread1, spread2, PPE** — 4 nonlinear-dynamics measures from the
  original paper's bespoke research code with no established library
  equivalent. A from-scratch reimplementation risked silently producing
  plausible-looking but wrong numbers, worse than leaving them missing for
  the model's own imputer — the same honest pattern this project used for
  heart_disease's `cp`/`slope` gap before that one got resolved by
  switching datasets (this one doesn't resolve the same way — there's no
  alternate voice dataset to switch to).
- **Population caveat**: recordings of English-speaking subjects with (for
  the Parkinson's group) an existing diagnosis, sustained-vowel phonation
  only — not representative of natural speech, other languages, or
  undiagnosed early-stage presentations.
