# 18. Viva / Project Review Preparation

Answers reference the actual implementation once built; for now each answer
points to the design document that will back it up.

**Q: Why isn't this just "symptoms → disease" like a typical ML demo?**
A: Because a raw symptom→disease classifier would hide how test
recommendations are made and would let an opaque model make clinical-workflow
decisions. This project separates a transparent, versioned rule engine
(`docs/11-confidence-risk.md`, master prompt §15) from the ML prediction
step, so every test recommendation is independently auditable.

**Q: How do you know the model's confidence is trustworthy?**
A: We don't treat raw softmax/probability output as confidence at all —
it's calibrated first (Brier score, reliability diagrams,
`08-ml-methodology.md`) and only the calibrated value feeds the Confidence
Service.

**Q: What does SHAP actually prove here?**
A: Only how the trained model weighted each input feature for this
prediction or in general — not medical causation. This distinction is
enforced in the UI copy and documented explicitly in `10-xai-methodology.md`.

**Q: What happens if the model is uncertain?**
A: It doesn't force an output — it returns `UNCERTAIN` or `INSUFFICIENT
INFORMATION` and the Risk Service escalates to `requires_professional_review
= true` rather than guessing (`11-confidence-risk.md`).

**Q: Why a public dataset instead of real hospital data?**
A: Real patient data requires IRB/ethics approval and legal agreements far
beyond an academic demonstration's scope. The UCI Heart Disease dataset is
public, documented, and lets the project be evaluated honestly on real
(if old and small) clinical measurements rather than fabricated data
(`06-dataset.md`).

**Q: What are the project's biggest limitations?**
A: Small dataset (303 records), no external/clinical validation, single-era
single-institution data, no demographic fairness guarantee given sample
size, and an emergency-detection layer that only covers a configured list of
patterns, not every possible emergency — all explicitly listed in
`19-risk-register.md` and `09-model-evaluation.md`.

**Q: Could this replace a doctor?**
A: No — by design. Every prediction is framed as an estimate with an
attached professional-review recommendation for uncertain/high-risk cases;
the medical disclaimer appears on every prediction screen and PDF report
(`13-privacy.md`).

More questions will be appended once the ML results, SHAP output, and full
test suite exist to answer them concretely rather than hypothetically.
