"""Application settings. Secrets come from the environment, never from source."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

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
    )
