# Recommendation Dataset

This directory contains data files for the Recommendation Agent's dataset-based matching layer.

## Files

| File | Description |
|------|-------------|
| `medical_test_recommendations.xlsx` | Kaggle dataset: "Symptoms Based Medical Test Recommendations" by Shoaib Ud-din (Apache 2.0). 1,498 rows, 3 columns: `Questions`, `Recommending medical tests`, `Disease `. |
| `lab_test_knowledge.json` | Controlled laboratory-test knowledge base for the 4 tests supported by this project (CBC, LFT, TFT, HbA1c). Single source of truth for aliases and symptom relationships. |

## Dataset Source

- **Name**: Symptoms Based Medical Test Recommendations
- **URL**: https://www.kaggle.com/datasets/shoaibuddin/symptoms-based-medical-test-recommendations
- **Author**: Shoaib Ud-din
- **License**: Apache 2.0
- **Records**: 1,498 rows across 30 disease classes (50 rows each)
- **Columns**: `Questions`, `Recommending medical tests`, `Disease ` (note: trailing space in column name)

## Adding New Laboratory Tests

To add a new test to the knowledge base:
1. Add a new entry to `lab_test_knowledge.json` with all required fields.
2. Update `test_normalizer.py` if new aliases are needed.
3. The Recommendation Agent will automatically recognise the new test without architectural changes.

Do **not** hardcode test names anywhere in the agent code — always use the knowledge base as the single source of truth.
