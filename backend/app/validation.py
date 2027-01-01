"""Input checks for auth and practice submissions."""

from __future__ import annotations

import uuid

from app.errors import AppError

_PASSWORD_MESSAGE = "Use 8 to 128 characters with at least one letter and one number."


def validation_error(fields: dict[str, str]) -> AppError:
    return AppError("Please check the highlighted fields.", status=400, code="validation_error", fields=fields)


def normalize_email(value) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip().lower()


def _email_shape_ok(email: str) -> bool:
    # Same accept set as ^[^@\s]+@[^@\s]+\.[^@\s]+$, without regex backtracking.
    if email.count("@") != 1:
        return False
    local, _, domain = email.partition("@")
    if not local or not domain:
        return False
    if any(ch.isspace() for ch in email):
        return False
    return len(domain) >= 3 and "." in domain[1:-1]


def email_problem(value) -> str | None:
    email = normalize_email(value)
    if not email or len(email) > 255 or not _email_shape_ok(email):
        return "Enter a valid email address."
    return None


def password_problem(value) -> str | None:
    if not isinstance(value, str) or not 8 <= len(value) <= 128:
        return _PASSWORD_MESSAGE
    if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
        return _PASSWORD_MESSAGE
    if "replace-with" in value.lower():
        return "Choose a real password before seeding or registering."
    return None


def name_problem(value, label: str) -> str | None:
    if not isinstance(value, str):
        return f"Enter your {label}."
    text = " ".join(value.split())
    if not 1 <= len(text) <= 80:
        return f"Enter a {label} of 1 to 80 characters."
    allowed = set(" -'.")
    if not any(ch.isalpha() for ch in text) or any(not (ch.isalpha() or ch in allowed) for ch in text):
        return f"Use letters in the {label}."
    return None


def clean_name(value: str) -> str:
    return " ".join(value.split())


def parse_id(value, label: str = "id") -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise AppError(f"That {label} is not valid.", status=400, code="invalid_id")


def json_object(payload) -> dict:
    if not isinstance(payload, dict):
        raise AppError("Request body must be a JSON object.", status=400, code="invalid_body")
    return payload
