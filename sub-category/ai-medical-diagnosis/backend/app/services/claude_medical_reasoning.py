"""Claude Medical Reasoning Service.

Uses the existing llm_client (which handles ANTHROPIC_API_KEY, timeouts,
and AppError) as the transport layer.  Adds a structured medical-reasoning
prompt layer on top.

Responsibilities:
- Receive structured clinical context (symptoms, severity, dataset results,
  diagnosis findings, knowledge-base tests).
- Ask Claude to evaluate which of the project's controlled lab tests
  (CBC / LFT / TFT / HbA1c) may be relevant.
- Enforce decision-support language — Claude must NOT declare a diagnosis,
  prescribe treatment, or invent tests outside the knowledge base.
- Restrict recommendations to tests present in lab_test_knowledge.json;
  anything else is marked 'unsupported_test'.
- Return a structured ClaudeReasoningOutput regardless of success or failure.
- NEVER crash the pipeline — all failure modes return a graceful output with
  status set accordingly.

Security:
- API key is consumed via settings.anthropic_api_key (env var only).
- Patient data sent to Claude is limited to the minimum required context.
- No patient PII (name, DOB, ID) is included in the Claude payload.
- API key is never logged.

Failure modes handled:
  'unavailable'        — API key unset or AppError from llm_client
  'malformed_response' — Claude returned non-JSON or unexpected schema
  'error'              — unexpected exception
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_KNOWLEDGE_BASE_PATH = (
    Path(__file__).resolve().parent.parent
    / "ml"
    / "datasets"
    / "recommendation"
    / "lab_test_knowledge.json"
)

# Allowed recommendation strength values for Claude's output.
_ALLOWED_STRENGTHS = frozenset(
    ["may_be_considered", "could_be_relevant", "discuss_with_professional", "insufficient_evidence"]
)


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class ClaudeTestEvaluation:
    """Claude's evaluation of a single candidate lab test."""

    test: str = ""
    source: str = "claude_reasoning"
    dataset_supported: bool = False      # Was this test in the dataset match?
    reason: str = ""
    recommendation_strength: str = "may_be_considered"
    status: str = "evaluated"           # "evaluated" | "unsupported_test"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "test": self.test,
            "source": self.source,
            "dataset_supported": self.dataset_supported,
            "reason": self.reason,
            "recommendation_strength": self.recommendation_strength,
            "status": self.status,
        }


@dataclass
class ClaudeReasoningOutput:
    """Full output from the Claude reasoning layer."""

    status: str = "success"             # "success" | "unavailable" | "malformed_response" | "error"
    status_detail: str = ""
    reasoning_summary: str = ""
    test_evaluations: List[ClaudeTestEvaluation] = field(default_factory=list)
    supported_evaluations: List[ClaudeTestEvaluation] = field(default_factory=list)   # status="evaluated"
    unsupported_evaluations: List[ClaudeTestEvaluation] = field(default_factory=list) # status="unsupported_test"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "status_detail": self.status_detail,
            "reasoning_summary": self.reasoning_summary,
            "test_evaluations": [e.to_dict() for e in self.test_evaluations],
            "supported_evaluations": [e.to_dict() for e in self.supported_evaluations],
            "unsupported_evaluations": [e.to_dict() for e in self.unsupported_evaluations],
        }


# ---------------------------------------------------------------------------
# Knowledge-base helper
# ---------------------------------------------------------------------------

def _load_supported_tests() -> List[str]:
    """Return canonical test names from the knowledge base."""
    try:
        with open(_KNOWLEDGE_BASE_PATH, encoding="utf-8") as fh:
            entries = json.load(fh)
        return [e["test_name"] for e in entries if e.get("supported_by_project")]
    except Exception as exc:
        logger.warning("Could not load lab_test_knowledge.json: %s", exc)
        return ["CBC", "LFT", "TFT", "HbA1c"]  # fallback — matches knowledge base


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------

def _build_system_prompt(supported_tests: List[str]) -> str:
    tests_list = ", ".join(supported_tests)
    return (
        "You are a clinical decision-support assistant integrated into a medical AI demonstration system. "
        "Your role is to evaluate which laboratory tests from a controlled, pre-approved list may be relevant "
        "for a patient based on their reported symptoms and available clinical context.\n\n"
        "STRICT CONSTRAINTS — you must follow these without exception:\n"
        f"1. You may ONLY recommend tests from this approved list: [{tests_list}].\n"
        "2. Do NOT recommend any test outside this list. If you identify a potentially relevant test that is "
        "not on the list, mark it as 'unsupported_test' — do not silently add it.\n"
        "3. Do NOT state that the patient definitely has a disease or is disease-free.\n"
        "4. Do NOT prescribe treatment or medication.\n"
        "5. Use decision-support language only: 'may be considered', 'could be relevant', "
        "'discuss with a healthcare professional', 'insufficient evidence'.\n"
        "6. Do NOT assign numerical confidence scores — use the allowed recommendation_strength values.\n"
        "7. Your output must be valid JSON matching the schema described in the user message.\n"
        "8. This is an academic demonstration system. Recommendations are for informational purposes only "
        "and do not replace professional medical evaluation.\n"
    )


def _build_user_message(
    symptoms: List[Dict[str, Any]],
    severity_score: float,
    dataset_tests: List[str],
    diagnosis_context: Dict[str, Any],
    supported_tests: List[str],
) -> str:
    symptom_lines = []
    for s in symptoms:
        name = s.get("name", "")
        sev = s.get("severity") or "unspecified"
        if name:
            symptom_lines.append(f"  - {name} (severity: {sev})")

    symptom_block = "\n".join(symptom_lines) if symptom_lines else "  None reported."
    dataset_block = ", ".join(dataset_tests) if dataset_tests else "None"
    tests_block = ", ".join(supported_tests)

    diag_summary = (
        f"Dataset: {diagnosis_context.get('dataset_name', 'unknown')} | "
        f"Prediction: {diagnosis_context.get('predicted_class', 'unknown')} | "
        f"Confidence: {diagnosis_context.get('confidence_label', 'unknown')} | "
        f"Risk: {diagnosis_context.get('risk_level', 'unknown')}"
    )

    schema_note = (
        '{\n'
        '  "reasoning_summary": "<brief clinical rationale — decision-support language only>",\n'
        '  "test_evaluations": [\n'
        '    {\n'
        '      "test": "<canonical test name from approved list>",\n'
        '      "dataset_supported": <true if dataset already matched this test, else false>,\n'
        '      "reason": "<clinical rationale — decision-support language>",\n'
        '      "recommendation_strength": "<one of: may_be_considered | could_be_relevant | '
        'discuss_with_professional | insufficient_evidence>",\n'
        '      "status": "<evaluated | unsupported_test>"\n'
        '    }\n'
        '  ]\n'
        '}'
    )

    return (
        f"PATIENT CONTEXT\n"
        f"---------------\n"
        f"Reported symptoms:\n{symptom_block}\n\n"
        f"Symptom severity score (0.0–1.0): {severity_score:.2f}\n\n"
        f"Recommendation dataset match result: {dataset_block}\n\n"
        f"Diagnosis agent summary: {diag_summary}\n\n"
        f"Approved laboratory tests for evaluation: {tests_block}\n\n"
        f"TASK\n"
        f"----\n"
        f"Evaluate which of the approved laboratory tests may be relevant for this patient. "
        f"For each test you evaluate, indicate whether it was already matched by the dataset. "
        f"Only include tests you have a clinical rationale to comment on — do not list all tests "
        f"just to fill the response.\n\n"
        f"Return ONLY valid JSON matching this schema (no markdown fences, no extra text):\n"
        f"{schema_note}"
    )


# ---------------------------------------------------------------------------
# Main service function
# ---------------------------------------------------------------------------

def evaluate_with_claude(
    symptoms: List[Dict[str, Any]],
    severity_score: float,
    dataset_match_result: Dict[str, Any],
    diagnosis_context: Optional[Dict[str, Any]] = None,
) -> ClaudeReasoningOutput:
    """Call Claude to evaluate laboratory test relevance.

    Args:
        symptoms:           Normalized symptom dicts from SymptomAgentOutput.
        severity_score:     Float 0.0–1.0 severity score from SymptomAgent.
        dataset_match_result: to_dict() output from DatasetMatchResult.
        diagnosis_context:  to_dict() output from DiagnosisAgentOutput (optional).

    Returns:
        ClaudeReasoningOutput — always returns, never raises.
    """
    # Import here to avoid circular imports and to fail gracefully if unavailable.
    try:
        from app.services import llm_client
        from app.core.exceptions import AppError
    except ImportError as exc:
        return ClaudeReasoningOutput(
            status="unavailable",
            status_detail=f"llm_client import failed: {exc}",
        )

    supported_tests = _load_supported_tests()
    dataset_tests = dataset_match_result.get("matched_tests_normalized", [])
    diag_ctx = diagnosis_context or {}

    system_prompt = _build_system_prompt(supported_tests)
    user_message = _build_user_message(
        symptoms=symptoms,
        severity_score=severity_score,
        dataset_tests=dataset_tests,
        diagnosis_context=diag_ctx,
        supported_tests=supported_tests,
    )

    # ---- Call Claude via existing llm_client ----------------------------
    try:
        raw_response = llm_client.call_text(
            system_prompt=system_prompt,
            turns=[{"role": "user", "content": user_message}],
            max_tokens=1200,
        )
    except AppError as exc:
        # API key unset, rate limit, or transient API failure.
        logger.warning("Claude API unavailable for medical reasoning: %s", exc.message)
        return ClaudeReasoningOutput(
            status="unavailable",
            status_detail=exc.message,
        )
    except Exception as exc:
        logger.error("Unexpected error calling Claude: %s", exc)
        return ClaudeReasoningOutput(
            status="error",
            status_detail=f"Unexpected error: {str(exc)[:200]}",
        )

    # ---- Parse JSON response --------------------------------------------
    try:
        # Strip any accidental markdown fences Claude might add.
        clean = raw_response.strip()
        if clean.startswith("```"):
            clean = "\n".join(clean.split("\n")[1:])
        if clean.endswith("```"):
            clean = clean[: clean.rfind("```")]
        parsed = json.loads(clean.strip())
    except json.JSONDecodeError as exc:
        logger.warning("Claude returned malformed JSON: %s", exc)
        return ClaudeReasoningOutput(
            status="malformed_response",
            status_detail=f"JSON parse error: {exc}",
        )

    # ---- Build structured output ----------------------------------------
    reasoning_summary = str(parsed.get("reasoning_summary", "")).strip()
    raw_evaluations = parsed.get("test_evaluations", [])

    supported_tests_set = set(supported_tests)
    evaluations: List[ClaudeTestEvaluation] = []
    supported_evals: List[ClaudeTestEvaluation] = []
    unsupported_evals: List[ClaudeTestEvaluation] = []

    for item in raw_evaluations:
        if not isinstance(item, dict):
            continue

        test_name = str(item.get("test", "")).strip()
        strength = str(item.get("recommendation_strength", "may_be_considered"))
        if strength not in _ALLOWED_STRENGTHS:
            strength = "may_be_considered"

        # Determine if this test is in the knowledge base.
        in_knowledge_base = test_name in supported_tests_set
        item_status = "evaluated" if in_knowledge_base else "unsupported_test"

        eval_item = ClaudeTestEvaluation(
            test=test_name,
            source="claude_reasoning",
            dataset_supported=bool(item.get("dataset_supported", False)),
            reason=str(item.get("reason", "")).strip(),
            recommendation_strength=strength,
            status=item_status,
        )
        evaluations.append(eval_item)
        if in_knowledge_base:
            supported_evals.append(eval_item)
        else:
            unsupported_evals.append(eval_item)

    if unsupported_evals:
        logger.info(
            "Claude suggested %d test(s) outside the knowledge base: %s",
            len(unsupported_evals),
            [e.test for e in unsupported_evals],
        )

    return ClaudeReasoningOutput(
        status="success",
        reasoning_summary=reasoning_summary,
        test_evaluations=evaluations,
        supported_evaluations=supported_evals,
        unsupported_evaluations=unsupported_evals,
    )
