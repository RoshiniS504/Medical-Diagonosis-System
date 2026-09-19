# 07. Data Dictionary

## heart_disease (`backend/app/ml/datasets/heart_disease/heart.csv`)

Field definitions for the 918-row Heart Failure Prediction dataset (see
`06-dataset.md`). Categorical codes verified directly against the file
(`cut`/`sort`/`uniq` per column) — an earlier draft of this table, written
for a different (raw UCI) source file, had `cp`/`slope` coded wrong; this
table describes the *actual* file now used, checked the same careful way.
Human-readable semantic labels (right-hand column) are what training and
inference both actually work with —
`backend/app/ml/preprocessing/labels_heart_disease.py` is the single source
of truth for this remapping, not this table.

| Field | Type | Raw values | Semantic label | Role |
|---|---|---|---|---|
| `Age` | numeric (years) | — | — | Profile |
| `Sex` | categorical | M, F | male, female | Profile |
| `ChestPainType` | categorical | TA, ATA, NAP, ASY | typical angina, atypical angina, non-anginal pain, asymptomatic | Lab (clinician-assessed) |
| `RestingBP` | numeric (mm Hg) | — (0 = missing, corrected to NaN on load) | — | Lab |
| `Cholesterol` | numeric (mg/dL) | — (0 = missing, corrected to NaN on load) | — | Lab |
| `FastingBS` | numeric (0/1) | 0, 1 | false, true (fasting blood sugar > 120 mg/dL) | Lab (entered as a yes/no categorical, stored as 0/1 to match the source) |
| `RestingECG` | categorical | Normal, ST, LVH | normal, st-t abnormality, left ventricular hypertrophy | Lab (clinician-assessed) |
| `MaxHR` | numeric (bpm) | — | — | Lab |
| `ExerciseAngina` | categorical | Y, N | yes, no | Symptom |
| `Oldpeak` | numeric | — | — | Lab |
| `ST_Slope` | categorical | Up, Flat, Down | up, flat, down | Lab (clinician-assessed) |
| `HeartDisease` | categorical (0/1) | — | — | Label (already binary — no transformation needed) |

### Numeric vs. categorical split

`app/ml/preprocessing/pipeline_heart_disease.py` splits features by the
source file's **own column dtype** rather than an arbitrary judgment call:
`Age`, `RestingBP`, `Cholesterol`, `FastingBS`, `MaxHR`, `Oldpeak` are
numeric columns in the CSV (including `FastingBS`, an already-binary 0/1
indicator — one-hot-encoding a binary numeric column would be redundant);
`Sex`, `ChestPainType`, `RestingECG`, `ExerciseAngina`, `ST_Slope` are the
file's own string columns (genuinely nominal, one-hot encoded).

### Missing values

`Cholesterol` (172/918 rows) and `RestingBP` (1/918 row) use `0` as a
missing-value sentinel — verified directly, not assumed (`06-dataset.md`).
Corrected to NaN on load (`dataset_heart_disease.py`), then handled by the
pipeline's median imputer at training/inference time — never treated as a
real measurement of zero.

### No permanently-unmappable feature

Every one of the 11 features above is derivable from patient profile +
symptoms + lab entries once that data is actually provided — a real
improvement over this project's earlier design (built around the raw UCI
file), which had two features (`cp`, `slope`) with no corresponding
capture at all. See `app/ml/inference/feature_mapping_heart_disease.py`
and its test suite (`test_feature_mapping.py::test_all_eleven_features_are_derivable_given_complete_data`).

### Duplicates / class distribution

Verified: 0 exact duplicate rows. Class distribution and any subgroup
breakdowns land here once `train_heart_disease.py` actually runs
(`backend/app/ml/README.md`) — not estimated in advance.

## diabetes (`backend/app/ml/datasets/diabetes/diabetes.csv`)

Field definitions for the 768-row Pima Indians Diabetes dataset (see
`06-dataset.md`). Every column is already numeric in the source file — no
semantic-label remapping needed (unlike heart_disease's abbreviated
string codes).

| Field | Type | Missing-value quirk | Role |
|---|---|---|---|
| `Pregnancies` | numeric (count) | none — 0 is a real, valid value | Lab (recorded as "Pregnancy History") |
| `Glucose` | numeric (mg/dL) | 0 = missing (5 rows), corrected to NaN on load | Lab |
| `BloodPressure` | numeric (mmHg, diastolic) | 0 = missing (35 rows), corrected to NaN on load | Lab |
| `SkinThickness` | numeric (mm, triceps skinfold) | 0 = missing (227 rows — 29.6%), corrected to NaN on load | Lab |
| `Insulin` | numeric (mu U/mL, 2-hour serum) | 0 = missing (374 rows — **48.8%**), corrected to NaN on load | Lab |
| `BMI` | numeric (kg/m²) | 0 = missing (11 rows), corrected to NaN on load | Lab |
| `DiabetesPedigreeFunction` | numeric (unitless risk score) | none — can legitimately be near 0 | Lab |
| `Age` | numeric (years) | none | Profile |
| `Outcome` | numeric (0/1) | — | Label (already binary — no transformation needed) |

### Numeric vs. categorical split

`app/ml/preprocessing/pipeline_diabetes.py`: all 8 features are numeric —
`CATEGORICAL_FEATURES` is an empty list, and `build_preprocessor()` only
builds the numeric (impute + scale) branch. No one-hot encoding at all,
unlike heart_disease.

### Missing values

Verified directly (`awk -F, 'NR>1 && $N==0'` per column, not assumed):
`Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, and `BMI` use `0` as
a missing-value sentinel; `dataset_diabetes.py` converts these to NaN on
load. `Pregnancies` and `Age` are never zero-as-missing — `Pregnancies=0` is
a real, common value in this dataset.

### No permanently-unmappable feature

All 8 features are derivable — 7 via lab entry
(`app/rules/diabetes/lab_reference_ranges.json`), 1 (`Age`) via patient
profile. See `app/ml/inference/feature_mapping_diabetes.py` and
`test_feature_mapping_diabetes.py::test_all_eight_features_derivable_given_complete_data`.

### Duplicates / class distribution

Land here once `train_diabetes.py` actually runs (`backend/app/ml/README.md`)
— not estimated in advance.

## parkinsons (`backend/app/ml/datasets/parkinsons/parkinsons.csv`)

Field definitions for the 195-row, 31-subject Oxford Parkinson's dataset
(see `06-dataset.md`). Every feature is numeric, computed once per
recording by `app/ml/inference/voice_feature_extraction.py` at upload time
— nothing is patient-profile- or symptom-derived, unlike the other two
conditions.

| Field | Computed via | Status |
|---|---|---|
| `MDVP:Fo(Hz)`, `MDVP:Fhi(Hz)`, `MDVP:Flo(Hz)` | Praat pitch analysis (mean/max/min F0) | ✅ Implemented |
| `MDVP:Jitter(%)`, `MDVP:Jitter(Abs)`, `MDVP:RAP`, `MDVP:PPQ`, `Jitter:DDP` | Praat point-process jitter measures (`Jitter:DDP` = 3×RAP by definition) | ✅ Implemented |
| `MDVP:Shimmer`, `MDVP:Shimmer(dB)`, `Shimmer:APQ3`, `Shimmer:APQ5`, `MDVP:APQ`, `Shimmer:DDA` | Praat shimmer measures (`MDVP:APQ` = 11-point APQ; `Shimmer:DDA` = 3×APQ3) | ✅ Implemented |
| `NHR`, `HNR` | Praat harmonicity (`NHR` derived from `HNR` via `10^(-HNR/10)`) | ✅ Implemented |
| `DFA`, `D2` | `nolds` (Detrended Fluctuation Analysis, correlation dimension) on the raw waveform | ✅ Implemented (best-effort — not a validated reproduction of the original paper's exact algorithm) |
| `RPDE`, `spread1`, `spread2`, `PPE` | — | ❌ **Not implemented** — no established library equivalent; always `None` |
| `status` | — | Label (already binary — no transformation needed) |

### Numeric vs. categorical split

All 22 features are numeric — `pipeline_parkinsons.py`'s
`CATEGORICAL_FEATURES` is empty, same structural simplicity as diabetes.

### Missing values

None in the source file itself (this dataset is complete). Every real
prediction still has at least the 4 unimplemented features missing —
structurally, not from data-quality issues — handled by the pipeline's
median imputer exactly like any other missing value.

### Subject grouping (repeated measures)

`name` encodes 31 distinct subjects across 195 recordings — parsed by
`dataset_parkinsons.py::extract_subject_group` for `train_parkinsons.py`'s
grouped train/validation/test split (`06-dataset.md`).

### Duplicates / class distribution

Land here once `train_parkinsons.py` actually runs
(`backend/app/ml/README.md`) — not estimated in advance.
