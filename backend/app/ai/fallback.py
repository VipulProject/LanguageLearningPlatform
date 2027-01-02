"""Use the preview model when a live OpenAI call cannot finish."""

from __future__ import annotations

import logging

from app.ai.assessment_generator import LlmAssessmentGenerator
from app.ai.errors import MODEL_RETRY_MESSAGE
from app.ai.mock_embeddings import MockEmbeddingService
from app.ai.mock_llm import MockLLMService
from app.errors import AppError

logger = logging.getLogger("lumen.ai")


class FallbackAssessmentGenerator:
    def __init__(self, primary: LlmAssessmentGenerator, settings):
        self.primary = primary
        self.fallback = LlmAssessmentGenerator(MockLLMService(), settings)
        self.used_fallback = False

    def generate(self, context: dict) -> list[dict]:
        self.used_fallback = False
        try:
            return self.primary.generate(context)
        except AppError as exc:
            if exc.code not in {"model_output", "model_timeout", "model_unavailable"}:
                raise
            logger.info("Assessment generation fell back to the preview model (%s)", exc.code)
            self.used_fallback = True
            return self.fallback.generate(context)

    def evaluate(self, items: list[dict]) -> list[dict]:
        self.used_fallback = False
        try:
            return self.primary.evaluate(items)
        except AppError as exc:
            if exc.code not in {"model_output", "model_timeout", "model_unavailable"}:
                raise
            logger.info("Assessment evaluation fell back to the preview model (%s)", exc.code)
            self.used_fallback = True
            return self.fallback.evaluate(items)


class FallbackLLMService:
    def __init__(self, primary):
        self.primary = primary
        self.fallback = MockLLMService()

    def complete_json(self, *, system: str, user: str, schema_name: str, timeout_seconds: float) -> dict:
        try:
            return self.primary.complete_json(
                system=system,
                user=user,
                schema_name=schema_name,
                timeout_seconds=timeout_seconds,
            )
        except AppError as exc:
            if exc.code not in {"model_output", "model_timeout", "model_unavailable"}:
                raise
            logger.info("Language model call fell back to the preview model (%s)", exc.code)
            return self.fallback.complete_json(
                system=system,
                user=user,
                schema_name=schema_name,
                timeout_seconds=timeout_seconds,
            )
        except Exception as exc:
            logger.info("Language model call fell back to the preview model (%s)", exc.__class__.__name__)
            return self.fallback.complete_json(
                system=system,
                user=user,
                schema_name=schema_name,
                timeout_seconds=timeout_seconds,
            )


class FallbackEmbeddingService:
    def __init__(self, primary):
        self.primary = primary
        self.fallback = MockEmbeddingService()
        self.model_name = getattr(primary, "model_name", self.fallback.model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            return self.primary.embed(texts)
        except AppError as exc:
            if exc.code not in {"model_output", "model_timeout", "model_unavailable"}:
                raise
            logger.info("Embedding call fell back to preview vectors (%s)", exc.code)
            self.model_name = self.fallback.model_name
            return self.fallback.embed(texts)


def preview_retry_message() -> str:
    return MODEL_RETRY_MESSAGE
