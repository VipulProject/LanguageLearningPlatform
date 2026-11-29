"""Split prep material into overlapping chunks without a third-party splitter."""

from __future__ import annotations

import re


def chunk_text(text: str, size: int = 700, overlap: int = 80) -> list[str]:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not cleaned:
        return []
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", cleaned) if part.strip()]
    sentences: list[str] = []
    for paragraph in paragraphs:
        pieces = [piece.strip() for piece in re.split(r"(?<=[.!?])\s+", paragraph) if piece.strip()]
        sentences.extend(pieces or [paragraph])
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > size:
            if current:
                chunks.append(current.strip())
                current = ""
            start = 0
            while start < len(sentence):
                chunks.append(sentence[start : start + size].strip())
                start += size - overlap
            continue
        candidate = f"{current} {sentence}".strip() if current else sentence
        if current and len(candidate) > size:
            chunks.append(current.strip())
            tail = current[-overlap:].strip()
            current = f"{tail} {sentence}".strip()
        else:
            current = candidate
    if current.strip():
        chunks.append(current.strip())
    kept = [chunk for chunk in chunks if len(chunk) >= 40]
    if kept:
        return kept
    return [cleaned[:size]]
