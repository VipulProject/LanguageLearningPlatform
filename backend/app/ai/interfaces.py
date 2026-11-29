"""Small interfaces. A preview model and OpenAI both satisfy them."""

from __future__ import annotations

from typing import Protocol


class ILLMService(Protocol):
    def complete_json(self, *, system: str, user: str, schema_name: str, timeout_seconds: float) -> dict:
        """Return one JSON object. Raise LLMOutputError when the body is not JSON."""


class IAssessmentGenerator(Protocol):
    def generate(self, context: dict) -> list[dict]:
        """Return validated question dicts. Star ratings are not part of this payload."""

    def evaluate(self, items: list[dict]) -> list[dict]:
        """Return one score and note per question, in the same order."""


class IEmbeddingService(Protocol):
    model_name: str

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one vector per text, in the same order."""
