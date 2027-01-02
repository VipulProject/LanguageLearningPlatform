"""OpenAI chat implementation. Constructed only when the provider is openai."""

from __future__ import annotations

import json
import logging

from app.ai.errors import LLMOutputError
from app.ai.schemas import normalize_model_payload, response_format
from app.config import Settings
from app.errors import AppError

logger = logging.getLogger("lumen.ai")


class OpenAILLMService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def complete_json(self, *, system: str, user: str, schema_name: str, timeout_seconds: float) -> dict:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise AppError(
                "Install the openai package before setting LLM_PROVIDER=openai.",
                status=503,
                code="model_unavailable",
            ) from exc
        client = OpenAI(
            api_key=self.settings.openai_api_key,
            timeout=max(1.0, timeout_seconds),
            max_retries=0,
            **({"base_url": self.settings.llm_base_url} if self.settings.llm_base_url else {}),
        )
        try:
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
        except json.JSONDecodeError as exc:
            raise LLMOutputError("invalid json") from exc
        except AppError:
            raise
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status in (401, 403):
                logger.info("Language model rejected the API key")
                raise AppError(
                    "The language model rejected the API key in backend/.env.",
                    status=503,
                    code="model_unavailable",
                ) from None
            if status in (429, 500, 502, 503, 504) or status is None:
                logger.info("Language model call failed (%s)", exc.__class__.__name__)
                raise LLMOutputError(exc.__class__.__name__) from None
            logger.info("Language model call failed (%s)", exc.__class__.__name__)
            raise LLMOutputError(exc.__class__.__name__) from None
        if not isinstance(payload, dict):
            raise LLMOutputError("object")
        return payload
