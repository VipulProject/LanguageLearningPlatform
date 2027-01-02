"""Local vector index keyed by the same id stored on each prep chunk.

A later Chroma-backed store can replace this class without changing routes.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

_LOCK = threading.Lock()


def _cosine(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or not left:
        return -1.0
    return sum(a * b for a, b in zip(left, right))


class LocalVectorStore:
    def __init__(self, path: Path):
        self.path = path

    def _read(self) -> dict:
        if not self.path.exists():
            return {"vectors": {}}
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"vectors": {}}
        if not isinstance(payload, dict) or not isinstance(payload.get("vectors"), dict):
            return {"vectors": {}}
        return payload

    def _write(self, payload: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(payload), encoding="utf-8")
        temporary.replace(self.path)

    def upsert(self, rows: list[tuple[str, list[float]]], model_name: str) -> None:
        if not rows:
            return
        with _LOCK:
            payload = self._read()
            for vector_id, vector in rows:
                payload["vectors"][vector_id] = {"model": model_name, "values": vector}
            self._write(payload)

    def delete(self, vector_ids: list[str]) -> None:
        if not vector_ids:
            return
        with _LOCK:
            payload = self._read()
            changed = False
            for vector_id in vector_ids:
                if vector_id in payload["vectors"]:
                    del payload["vectors"][vector_id]
                    changed = True
            if changed:
                self._write(payload)

    def keep_only(self, allowed_ids: set[str]) -> list[str]:
        with _LOCK:
            payload = self._read()
            removed = [vector_id for vector_id in payload["vectors"] if vector_id not in allowed_ids]
            if removed:
                for vector_id in removed:
                    del payload["vectors"][vector_id]
                self._write(payload)
            return removed

    def missing(self, vector_ids: list[str], model_name: str) -> list[str]:
        with _LOCK:
            stored = self._read()["vectors"]
        absent = []
        for vector_id in vector_ids:
            row = stored.get(vector_id)
            if not isinstance(row, dict) or row.get("model") != model_name or not isinstance(row.get("values"), list):
                absent.append(vector_id)
        return absent

    def rank(self, vector_ids: list[str], query: list[float], model_name: str, limit: int = 3) -> list[str]:
        with _LOCK:
            stored = self._read()["vectors"]
        scored = []
        for vector_id in vector_ids:
            row = stored.get(vector_id)
            if not isinstance(row, dict) or row.get("model") != model_name:
                continue
            values = row.get("values")
            if not isinstance(values, list):
                continue
            score = _cosine(query, values)
            if score <= 0 and len(vector_ids) > 1:
                continue
            scored.append((score, vector_id))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [vector_id for score, vector_id in scored[:limit] if score > 0 or len(scored) == 1]
