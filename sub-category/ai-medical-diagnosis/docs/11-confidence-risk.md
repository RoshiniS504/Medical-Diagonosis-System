# 11. Confidence & Risk Engines

Two separate, config-driven services (§36–37). Neither hardcodes thresholds;
all three read from environment/configuration (`CONFIDENCE_THRESHOLD_HIGH`,
`CONFIDENCE_THRESHOLD_MODERATE`, `COMPLETENESS_THRESHOLD_INSUFFICIENT` in
`.env.example`).

## Confidence Service — built, Phase 15 (`app/services/confidence_service.py`)

Input: calibrated probability of the positive class (never the raw,
uncalibrated model probability — see `08-ml-methodology.md` calibration
section) **and** `feature_completeness` (§27's missing-data-completeness
criterion, already recorded on every prediction since Phase 14).

Since this is binary classification, "the probability margin between the
top two classes" is a single number: `confidence_score = max(p, 1 - p)` —
the calibrated probability of whichever class the model actually
predicted. **This is what gets thresholded, not the raw positive-class
probability `p` directly** — an earlier draft of this doc's pseudocode
didn't make that distinction, which would have been a real bug: a
probability of `0.1` is a *confident negative* prediction (exactly as
strong as a `0.9` positive one), not a "low confidence" one, and applying
the thresholds below to raw `p` would have mislabeled it. Fixed here
alongside the implementation.

```text
if feature_completeness < COMPLETENESS_THRESHOLD_INSUFFICIENT:
    confidence_label = INSUFFICIENT_INFORMATION      # never a forced label (§27)
else:
    confidence_score = max(p, 1 - p)
    HIGH:      confidence_score >= CONFIDENCE_THRESHOLD_HIGH
    MODERATE:  CONFIDENCE_THRESHOLD_MODERATE <= confidence_score < CONFIDENCE_THRESHOLD_HIGH
    LOW:       confidence_score < CONFIDENCE_THRESHOLD_MODERATE
```

Defaults: `CONFIDENCE_THRESHOLD_HIGH=0.75`, `CONFIDENCE_THRESHOLD_MODERATE=0.55`,
`COMPLETENESS_THRESHOLD_INSUFFICIENT=0.75` — the last one chosen as the
exact point that separates parkinsons' best-case voice-feature
completeness (18 of 22 features, ≈0.818, RPDE/spread1/spread2/PPE always
missing) from its worst case (16 of 22, ≈0.727, when the best-effort
DFA/correlation-dimension estimation additionally fails to converge on a
given recording) — see `docs/19-risk-register.md`. Under heart_disease/
diabetes's "all recommended lab tests valid" prediction gate, `Age`/`Sex`
are the only features that can ever be missing for heart_disease (capped
at 2/11 ≈ 0.818, never below the threshold), so `INSUFFICIENT_INFORMATION`
is presently unreachable for that condition — a single diabetes symptom
recommending only a few of the 8 lab-derived features (`test_diabetes.py::test_diabetes_prediction_succeeds_and_persists`,
3/8 = 0.375) makes it a real, tested path for diabetes.

`app/services/confidence_service.py` returns `(confidence_label,
uncertainty_state)` together — `uncertainty_state` is the identical
classification in §27's own wording (`CONFIDENT` / `MODERATE_CONFIDENCE` /
`UNCERTAIN` / `INSUFFICIENT_INFORMATION`), stored in its own column rather
than derived client-side, so §26's "never conflate raw probability with
confidence" separation extends to keeping these two human-facing labels
independently traceable too.

**Scope boundary**: this service does **not** produce the 5th §27 state,
`HIGH-RISK / REVIEW REQUIRED` — that is the Risk Service's job (below,
Phase 17, not yet built), which is what combines a prediction's confidence
with `visits.requires_professional_review` (the emergency-pattern flag set
independently at symptom intake, Phase 8) and the "escalate, never falsely
reassure" rule described below. Folding that in at the confidence-service
layer would mean building Phase 17's design early and incompletely.

## Risk Service — built, Phase 17 (`app/services/risk_service.py`)

Input: a prediction's calibrated `probability` (of the positive class) +
`confidence_label` (Phase 15) + `visits.requires_professional_review` (the
emergency-pattern flag set independently at symptom intake, Phase 8). No
separate model or new configurable threshold — `risk_level` is derived
purely from categories Phase 15 already thresholded, plus the prediction's
own sign (`probability >= 0.5`); a second, disconnected numeric threshold
here would just be a duplicate knob for the same underlying number.

Output:

```json
{
  "risk_level": "LOW | MODERATE | HIGH | UNCERTAIN",
  "requires_professional_review": true,
  "reason": "human-readable justification"
}
```

Exact decision table (safety-first precedence, top rule wins):

| Condition | `risk_level` | `requires_professional_review` |
|---|---|---|
| Emergency-warning symptom pattern flagged | `HIGH` | `true` — regardless of the prediction itself (§39: no diagnosis attempted) |
| `confidence_label` is `LOW` or `INSUFFICIENT_INFORMATION` | `UNCERTAIN` | `true` — never force a confident-sounding risk level out of a prediction the system isn't confident in |
| `HIGH` confidence, positive prediction | `HIGH` | `true` |
| `HIGH` confidence, negative prediction | `LOW` | `false` |
| `MODERATE` confidence, positive prediction | `MODERATE` | `true` — a positive finding is never quietly waved through, even at only moderate confidence |
| `MODERATE` confidence, negative prediction | `MODERATE` | `false` |

Generated **synchronously alongside the prediction** (`prediction_service.run_prediction`,
same transaction as `Prediction` + its confidence label + its SHAP
explanation, per NFR-014), not lazily on first read —
`GET /api/v1/risk/{prediction_id}` is a pure read of the already-stored
row. `PredictionResponse.requires_professional_review` (`/predictions`)
has reflected this risk assessment's own value since Phase 17, not the
raw visit-level emergency flag directly — a strict refinement, since the
emergency case is still always `true` here too, plus more cases §37 flags
on its own.

## Human-in-the-loop (§38)

```text
AI prediction → Professional review recommended → Human evaluation → Final decision outside the AI system
```

The UI visually separates "AI output" (prediction, confidence, SHAP, risk)
from "Professional decision" — the latter is never rendered as something the
system itself performs.

## Emergency safety layer (§39)

A small, versioned list of emergency-warning symptom patterns
(`app/rules/emergency_patterns.json`, alongside `diagnostic_rules.json`)
triggers an emergency banner instead of any *prediction* attempt. The system
explicitly does not claim to detect every emergency — this is disclosed in
the UI copy next to the banner and in `13-privacy.md`.

**Implementation note (Phase 7-8)**: an emergency match does not suppress
rule-based test recommendations — recommending a test is not the same as
diagnosing, and both can be true at once ("this may be an emergency, seek
care immediately" alongside "here are the standard tests your symptoms would
normally prompt"). `rule_engine_service.check_emergency()` runs before, and
independently of, `evaluate_rules()`; a match only sets
`visits.requires_professional_review = true` and surfaces the warning
message — it never blocks or alters the ML prediction step once that exists
(Phase 14), which is the actual "no diagnosis attempt" boundary §39 cares
about.
