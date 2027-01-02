"""Choose the preview or OpenAI implementation from the environment."""

from __future__ import annotations

import logging

from app.ai.assessment_generator import LlmAssessmentGenerator
from app.ai.errors import MODEL_UNAVAILABLE_MESSAGE
from app.ai.fallback import FallbackAssessmentGenerator, FallbackLLMService
from app.ai.mock_embeddings import MockEmbeddingService
from app.ai.mock_llm import MockLLMService
from app.ai.openai_embeddings import OpenAIEmbeddingService
from app.ai.openai_llm import OpenAILLMService
from app.config import Settings, current_settings
from app.errors import AppError

logger = logging.getLogger("lumen.ai")


def _require_openai(settings: Settings) -> None:
    key = settings.openai_api_key.lower()
    if len(settings.openai_api_key) < 20 or "your_openai_api_key_here" in key or "replace-with" in key:
        logger.info("OpenAI provider is missing a usable API key")
        raise AppError(MODEL_UNAVAILABLE_MESSAGE, status=503, code="model_unavailable")
    if not settings.llm_model:
        logger.info("OpenAI provider is missing LLM_MODEL")
        raise AppError(MODEL_UNAVAILABLE_MESSAGE, status=503, code="model_unavailable")
    if not settings.embedding_model:
        logger.info("OpenAI provider is missing EMBEDDING_MODEL")
        raise AppError(MODEL_UNAVAILABLE_MESSAGE, status=503, code="model_unavailable")


def build_llm(settings: Settings | None = None):
    settings = settings or current_settings()
    if settings.llm_provider == "openai":
        _require_openai(settings)
        return FallbackLLMService(OpenAILLMService(settings))
    return MockLLMService()


def build_embeddings(settings: Settings | None = None):
    settings = settings or current_settings()
    if settings.llm_provider == "openai":
        _require_openai(settings)
        return OpenAIEmbeddingService(settings)
    return MockEmbeddingService()


def build_assessment_generator(settings: Settings | None = None):
    settings = settings or current_settings()
    if settings.llm_provider == "openai":
        primary = LlmAssessmentGenerator(OpenAILLMService(settings), settings)
        return FallbackAssessmentGenerator(primary, settings)
    return LlmAssessmentGenerator(build_llm(settings), settings)
