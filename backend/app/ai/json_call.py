"""One retry budget for invalid JSON. The clock is the backend timeout."""

from __future__ import annotations

import logging
import time

from app.ai.errors import LLMOutputError, MODEL_RETRY_MESSAGE, MODEL_TIMEOUT_MESSAGE
from app.ai.schemas import normalize_model_payload
from app.errors import AppError

logger = logging.getLogger("lumen.ai")


def call_json(llm, *, system: str, user: str, schema_name: str, validate, attempts: int, timeout_seconds: float):
    deadline = time.monotonic() + timeout_seconds
    last_error: LLMOutputError | None = None
    timed_out = False
    for _ in range(max(1, attempts)):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            timed_out = True
            break
        try:
            payload = llm.complete_json(
                system=system,
                user=user,
                schema_name=schema_name,
                timeout_seconds=remaining,
            )
            return validate(normalize_model_payload(payload, schema_name))
        except AppError:
            raise
        except (LLMOutputError, ValueError) as exc:
            last_error = exc if isinstance(exc, LLMOutputError) else LLMOutputError("invalid", kind="invalid")
            logger.info("Rejected %s output (%s)", schema_name, last_error.kind)
        except Exception as exc:
            last_error = LLMOutputError(exc.__class__.__name__, kind="invalid")
            logger.info("Language model call failed (%s)", exc.__class__.__name__)
    if timed_out or (last_error is not None and last_error.kind == "timeout"):
        raise AppError(MODEL_TIMEOUT_MESSAGE, status=502, code="model_timeout")
    if last_error is not None:
        raise AppError(last_error.user_message, status=502, code="model_output")
    raise AppError(MODEL_RETRY_MESSAGE, status=502, code="model_output")
