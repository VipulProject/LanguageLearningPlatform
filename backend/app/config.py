"""Application settings. Secrets come from the environment, never from source."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from app.constants import LLM_PROVIDERS

BACKEND_ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = BACKEND_ROOT / "static"
INSTANCE_DIR = BACKEND_ROOT / "instance"
_PLACEHOLDER_MARKERS = ("replace-with", "your_openai_api_key_here", "changeme")


@dataclass(frozen=True)
class Settings:
    secret_key: str
    jwt_secret_key: str
    database_url: str
    cors_origins: tuple[str, ...]
    debug: bool
    llm_provider: str
    llm_model: str
    llm_base_url: str
    openai_api_key: str
    embedding_model: str
    llm_timeout_seconds: int
    llm_max_retries: int


def _secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    lowered = value.lower()
    if len(value) < 32 or any(marker in lowered for marker in _PLACEHOLDER_MARKERS):
        raise RuntimeError(
            f"{name} must be a unique value of at least 32 characters in backend/.env"
        )
    return value


def _origins() -> tuple[str, ...]:
    raw = os.environ.get("CORS_ORIGINS", "http://127.0.0.1:3000,http://localhost:3000")
    origins = tuple(part.strip().rstrip("/") for part in raw.split(",") if part.strip())
    if not origins or "*" in origins:
        raise RuntimeError("CORS_ORIGINS must list localhost origins and cannot be *")
    for origin in origins:
        if not (origin.startswith("http://127.0.0.1:") or origin.startswith("http://localhost:")):
            raise RuntimeError("CORS_ORIGINS is limited to http://127.0.0.1 and http://localhost")
    return origins


def _provider() -> str:
    value = os.environ.get("LLM_PROVIDER", "mock").strip().lower() or "mock"
    if value not in LLM_PROVIDERS:
        raise RuntimeError("LLM_PROVIDER must be mock or openai")
    return value


def _bounded_int(name: str, default: int, low: int, high: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise RuntimeError(f"{name} must be a whole number") from None
    if not low <= value <= high:
        raise RuntimeError(f"{name} must be between {low} and {high}")
    return value


def load_settings() -> Settings:
    load_dotenv(BACKEND_ROOT / ".env")
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    (STATIC_DIR / "media").mkdir(parents=True, exist_ok=True)

    secret_key = _secret("SECRET_KEY")
    jwt_secret_key = _secret("JWT_SECRET_KEY")
    if secret_key == jwt_secret_key:
        raise RuntimeError("SECRET_KEY and JWT_SECRET_KEY must be different")

    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not database_url:
        database_url = "sqlite:///" + (INSTANCE_DIR / "lumen.db").resolve().as_posix()

    debug = os.environ.get("FLASK_DEBUG", "0").strip() == "1"
    return Settings(
        secret_key=secret_key,
        jwt_secret_key=jwt_secret_key,
        database_url=database_url,
        cors_origins=_origins(),
        debug=debug,
        llm_provider=_provider(),
        llm_model=os.environ.get("LLM_MODEL", "").strip(),
        llm_base_url=os.environ.get("LLM_BASE_URL", "").strip().rstrip("/"),
        openai_api_key=os.environ.get("OPENAI_API_KEY", "").strip(),
        embedding_model=os.environ.get("EMBEDDING_MODEL", "").strip(),
        llm_timeout_seconds=_bounded_int("LLM_TIMEOUT_SECONDS", 30, 5, 120),
        llm_max_retries=_bounded_int("LLM_MAX_RETRIES", 3, 1, 3),
    )


def current_settings() -> Settings:
    """Settings for this process. Routes read them; nothing here is sent to the browser."""
    try:
        from flask import current_app

        stored = current_app.config.get("SETTINGS")
    except RuntimeError:
        stored = None
    return stored or load_settings()
