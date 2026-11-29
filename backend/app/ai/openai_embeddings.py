"""OpenAI embeddings. Indexing and querying must use EMBEDDING_MODEL from the environment."""

from __future__ import annotations

import logging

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
        except ImportError as exc:
            raise AppError(
                "Install the openai package before setting LLM_PROVIDER=openai.",
                status=503,
                code="model_unavailable",
            ) from exc
        client = OpenAI(
            api_key=self.settings.openai_api_key,
            timeout=max(1.0, float(self.settings.llm_timeout_seconds)),
            max_retries=0,
            **({"base_url": self.settings.llm_base_url} if self.settings.llm_base_url else {}),
        )
        try:
            response = client.embeddings.create(model=self.model_name, input=texts)
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            logger.info("Embedding call failed (%s)", exc.__class__.__name__)
            if status in (401, 403):
                raise AppError(
                    "The language model rejected the API key in backend/.env.",
                    status=503,
                    code="model_unavailable",
                ) from None
            raise AppError(
                "The embedding request did not complete. Try again in a moment.",
                status=502,
                code="model_output",
            ) from None
        ordered = sorted(response.data, key=lambda item: item.index)
        if len(ordered) != len(texts):
            raise AppError(
                "The embedding request did not complete. Try again in a moment.",
                status=502,
                code="model_output",
            )
        return [list(item.embedding) for item in ordered]
