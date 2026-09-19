"""Shared Anthropic client construction/call — extracted from
conversation_service.py so clinical_summary_service.py doesn't duplicate
it (§61 "don't duplicate"). Fails closed, never mocked, if
`ANTHROPIC_API_KEY` is unset — same contract both callers already relied
on.
"""
import anthropic

from app.core.config import settings
from app.core.exceptions import AppError


def client() -> anthropic.Anthropic:
    if not settings.anthropic_api_key:
        raise AppError(
            "CONVERSATION_NOT_CONFIGURED",
            "The conversational assistant is not configured (ANTHROPIC_API_KEY is unset). "
            "This feature fails closed rather than fabricating a response.",
            503,
        )
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def call_text(system_prompt: str, turns: list[dict[str, str]], max_tokens: int | None = None) -> str:
    """Isolated so tests can monkeypatch this one function instead of the
    whole Anthropic SDK. Returns the concatenated text of every text block
    in the reply."""
    anthropic_client = client()
    try:
        response = anthropic_client.messages.create(
            model=settings.anthropic_model,
            max_tokens=max_tokens or settings.anthropic_max_tokens,
            system=system_prompt,
            messages=turns,
        )
    except anthropic.APIError as exc:
        raise AppError(
            "CONVERSATION_UNAVAILABLE",
            "The conversational assistant is temporarily unavailable. Please try again.",
            503,
        ) from exc

    text = "".join(block.text for block in response.content if getattr(block, "type", None) == "text").strip()
    return text or "I'm not able to provide a reply right now."
