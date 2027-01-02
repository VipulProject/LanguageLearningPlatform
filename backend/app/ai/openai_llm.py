"""OpenAI chat implementation. Constructed only when the provider is openai."""

from __future__ import annotations

import json
import logging

from app.ai.errors import LLMOutputError, MODEL_UNAVAILABLE_MESSAGE
from app.ai.schemas import normalize_model_payload, response_format
from app.config import Settings
from app.errors import AppError

logger = logging.getLogger("lumen.ai")

_TIMEOUT_NAMES = {
    "APITimeoutError",
    "TimeoutError",
    "ReadTimeout",
    "ConnectTimeout",
    "WriteTimeout",
    "PoolTimeout",
}
_NETWORK_NAMES = {
    "APIConnectionError",
    "APIConnectionTimeoutError",
    "ConnectError",
    "NetworkError",
}


def _status_code(exc: BaseException) -> int | None:
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return status
    response = getattr(exc, "response", None)
    nested = getattr(response, "status_code", None)
    return nested if isinstance(nested, int) else None


def _kind_for(exc: BaseException) -> str:
    name = exc.__class__.__name__
    status = _status_code(exc)
    if status == 429 or name == "RateLimitError":
        return "rate_limit"
    if name in _TIMEOUT_NAMES or "Timeout" in name:
        return "timeout"
    if status is None or status >= 500 or name in _NETWORK_NAMES:
        return "network"
    return "invalid"


def raise_for_provider_error(exc: BaseException, *, action: str) -> None:
    """Log a provider failure without secrets, then raise a safe error."""
    status = _status_code(exc)
    logger.info("%s failed (%s, status=%s)", action, exc.__class__.__name__, status)
    if status in (401, 403):
        raise AppError(MODEL_UNAVAILABLE_MESSAGE, status=503, code="model_unavailable") from None
    raise LLMOutputError(exc.__class__.__name__, kind=_kind_for(exc)) from None


class OpenAILLMService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def complete_json(self, *, system: str, user: str, schema_name: str, timeout_seconds: float) -> dict:
        try:
            from openai import OpenAI
        except ImportError:
            logger.info("OpenAI package is not installed")
            raise AppError(MODEL_UNAVAILABLE_MESSAGE, status=503, code="model_unavailable") from None
        timeout = max(0.1, float(timeout_seconds))
        try:
            client = OpenAI(
                api_key=self.settings.openai_api_key,
                timeout=timeout,
                max_retries=0,
                **({"base_url": self.settings.llm_base_url} if self.settings.llm_base_url else {}),
            )
            response = client.chat.completions.create(
                model=self.settings.llm_model,
                temperature=0.2,
                response_format=response_format(schema_name),
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            raw = response.choices[0].message.content or ""
            payload = normalize_model_payload(json.loads(raw), schema_name)
        except json.JSONDecodeError:
            logger.info("Language model returned invalid JSON (%s)", schema_name)
            raise LLMOutputError("invalid json", kind="invalid") from None
        except (IndexError, AttributeError, TypeError, KeyError) as exc:
            logger.info("Language model returned an unusable body (%s)", exc.__class__.__name__)
            raise LLMOutputError(exc.__class__.__name__, kind="invalid") from None
        except AppError:
            raise
        except LLMOutputError:
            raise
        except Exception as exc:
            raise_for_provider_error(exc, action="Language model call")
        if not isinstance(payload, dict):
            raise LLMOutputError("object", kind="invalid")
        return payload
