"""Deterministic preview vectors so search can rank uploaded text without an API key."""

from __future__ import annotations

import hashlib
import math
import re

_DIMENSIONS = 48


def _embed_one(text: str) -> list[float]:
    vector = [0.0] * _DIMENSIONS
    tokens = re.findall(r"[a-z0-9]+", text.lower()) or ["empty"]
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        bucket = digest[0] % _DIMENSIONS
        sign = 1.0 if digest[1] % 2 == 0 else -1.0
        vector[bucket] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


class MockEmbeddingService:
    model_name = "preview-hash"

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [_embed_one(text) for text in texts]
