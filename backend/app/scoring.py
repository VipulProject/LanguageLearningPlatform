"""Practice answer comparison. Accents and casing are forgiven on short answers."""

from __future__ import annotations

import re
import unicodedata

from app.constants import MULTIPLE_CHOICE, SHORT_ANSWER
from app.errors import AppError


def normalize_answer(value: str) -> str:
    text = unicodedata.normalize("NFD", value.strip().casefold())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def score_answer(question, submitted: str) -> bool:
    if question.QuestionType == MULTIPLE_CHOICE:
        options = question.Options if isinstance(question.Options, list) else []
        if submitted not in options:
            raise AppError(
                "Choose one of the given answers.",
                status=400,
                code="validation_error",
                fields={"submittedAnswer": "Choose one of the given answers."},
            )
        return submitted == question.ExpectedAnswer
    if question.QuestionType == SHORT_ANSWER:
        return normalize_answer(submitted) == normalize_answer(question.ExpectedAnswer or "")
    raise AppError("This question cannot be scored yet.", status=400, code="unsupported_question")
