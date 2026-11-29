"""Token-bounded learner context. Only the newest practice attempts are kept."""

from __future__ import annotations

import json

from app.constants import CONTEXT_ATTEMPT_LIMIT, CONTEXT_TOKEN_BUDGET


def clip(value: str, limit: int) -> str:
    text = " ".join((value or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def estimate_tokens(payload: dict) -> int:
    return max(1, len(json.dumps(payload, ensure_ascii=False)) // 4)


def bound_context(context: dict) -> dict:
    attempts = list(context.get("recentAttempts") or [])[:CONTEXT_ATTEMPT_LIMIT]
    bounded = {**context, "recentAttempts": attempts}
    while len(bounded["recentAttempts"]) > 1 and estimate_tokens(bounded) > CONTEXT_TOKEN_BUDGET:
        bounded["recentAttempts"].pop()
    return bounded
