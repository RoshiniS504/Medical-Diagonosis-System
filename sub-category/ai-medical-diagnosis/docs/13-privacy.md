# 13. Privacy Notice & Consent

Displayed in full at registration (FR-001) and re-linkable from Settings at
any time. Recorded as a `consent_records` row (`patient_id`, `notice_version`,
`acknowledged`, `acknowledged_at` — `04-database-design.md`).

## Notice text (v1.1 — versioned; any wording change bumps the version)

**v1.1 (Phase 18)**: the "Third-party processing" paragraph below now also
discloses that a brief summary of the patient's own other visits is sent to
Anthropic's Claude API alongside the current visit — v1.0 said only "the
current visit's structured data," which undersold what
`conversation_service._build_context_block` actually sends once "relevant
history" (§41) was implemented. Existing patients are prompted to
re-acknowledge on next login (see "Consent record" below).

> **Purpose of data collection.** This system collects the symptoms,
> laboratory results, and conversation you provide to generate an AI-assisted,
> decision-support prediction, its explanation, and a visit history/PDF
> report you can share with a healthcare professional.
>
> **AI decision-support disclaimer.** Predictions are produced by a machine
> learning model trained on a public research dataset. They are estimates,
> not diagnoses, and are always shown with a probability and confidence
> level rather than a certainty claim.
>
> **Data storage.** Your data is stored in a PostgreSQL database associated
> with your account and is not shared with other users. Conversational
> messages you send may be transmitted to Anthropic's Claude API strictly to
> generate a response about your current visit; see "Third-party processing"
> below.
>
> **Security.** Passwords are hashed (never stored in plain text); access to
> your data requires your authenticated session; all requests are
> authorization-checked server-side.
>
> **System limitations.** This system does not analyze medical images, does
> not prescribe medication, cannot detect every medical emergency, and has
> not undergone clinical validation. See `09-model-evaluation.md` and
> `19-risk-register.md` for documented limitations.
>
> **Professional care.** This system does not replace a qualified healthcare
> professional. If you are experiencing a medical emergency, seek immediate
> emergency care.
>
> **Third-party processing.** When you use the conversational assistant, the
> current visit's structured data — symptoms, recommended tests, laboratory
> or voice results, prediction, confidence, risk, and SHAP explanation — is
> sent to Anthropic's Claude API to generate a response, along with a brief,
> capped summary (condition and outcome only, never raw symptom/lab detail)
> of your own most recent other visits, if any. No other patient's data is
> ever included — this is enforced by the system query itself, not only by
> instruction to the assistant.

## Consent record

Stored fields: `notice_version`, `acknowledged` (boolean), `acknowledged_at`
(timestamp). A patient cannot proceed past registration without
acknowledging the current notice version; if the notice is later updated,
existing patients are prompted to re-acknowledge on next login.

## No compliance claim

This project does **not** claim HIPAA, GDPR, or any other regulatory
compliance unless a specific control is actually implemented and verified.
Compliance claims are a common source of unverifiable, harmful assertions in
academic projects (§12) — this document instead lists concrete, checkable
controls in `12-security.md` and `56-backup-recovery` (see
`15-deployment.md`).

## Data lifecycle (§54)

```
Collection → Validation → Processing → Storage → Retrieval → Prediction →
Report → Audit → Retention → Deletion
```

Retention: patient data is retained until the patient requests deletion
(FR-026) or the academic project's demonstration period ends, whichever is
first (see `19-risk-register.md` for the caveat that no automated retention
job exists yet). Deletion: soft-delete on request, with a documented grace
period before any hard delete is implemented.

## Medical disclaimer (§70, shown on every prediction/report screen)

> "This system provides AI-assisted decision-support information for
> demonstration and educational purposes. It is not a substitute for
> professional medical diagnosis, treatment or emergency care."

No claim of medical certification, clinical approval, physician replacement,
or guaranteed accuracy is ever made in the UI, API responses, PDF report, or
conversational assistant output (§91).
