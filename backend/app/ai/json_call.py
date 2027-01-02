"""One retry budget for invalid JSON. The clock is the backend timeout."""

from __future__ import annotations

import logging
import time

from app.ai.errors import LLMOutputError
from app.ai.schemas import normalize_model_payload
from app.errors import AppError

logger = logging.getLogger("lumen.ai")


def call_json(llm, *, system: str, user: str, schema_name: str, validate, attempts: int, timeout_seconds: float):
    deadline = time.monotonic() + timeout_seconds
    for _ in range(attempts):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        try:
            payload = llm.complete_json(
                system=system,
                user=user,
                schema_name=schema_name,
                timeout_seconds=remaining,
            )
            return validate(normalize_model_payload(payload, schema_name))
        except (LLMOutputError, ValueError):
            logger.info("Rejected %s output", schema_name)
    raise AppError(
        "The language model did not return a usable result. Try again in a moment.",
        status=502,
        code="model_output",
    )
