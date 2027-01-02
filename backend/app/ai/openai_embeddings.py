"""OpenAI embeddings. Indexing and querying must use EMBEDDING_MODEL from the environment."""

from __future__ import annotations

import logging

from app.ai.errors import LLMOutputError, MODEL_RETRY_MESSAGE, MODEL_UNAVAILABLE_MESSAGE
from app.ai.openai_llm import raise_for_provider_error
from app.config import Settings
from app.errors import AppError

logger = logging.getLogger("lumen.ai")


class OpenAIEmbeddingService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model_name = settings.embedding_model

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            from openai import OpenAI
        except ImportError:
            logger.info("OpenAI package is not installed")
            raise AppError(MODEL_UNAVAILABLE_MESSAGE, status=503, code="model_unavailable") from None
        try:
            client = OpenAI(
                api_key=self.settings.openai_api_key,
                timeout=max(0.1, float(self.settings.llm_timeout_seconds)),
                max_retries=0,
                **({"base_url": self.settings.llm_base_url} if self.settings.llm_base_url else {}),
            )
            response = client.embeddings.create(model=self.model_name, input=texts)
            ordered = sorted(response.data, key=lambda item: item.index)
            if len(ordered) != len(texts):
                raise AppError(MODEL_RETRY_MESSAGE, status=502, code="model_output")
            return [list(item.embedding) for item in ordered]
        except AppError:
            raise
        except Exception as exc:
            try:
                raise_for_provider_error(exc, action="Embedding call")
            except LLMOutputError as mapped:
                code = "model_timeout" if mapped.kind == "timeout" else "model_output"
                raise AppError(mapped.user_message, status=502, code=code) from None
