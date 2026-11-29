"""Assessment generation and evaluation. Both go through ILLMService."""

from __future__ import annotations

import json

from app.ai.contracts import validate_evaluations, validate_questions
from app.ai.json_call import call_json
from app.config import Settings

_QUESTION_SYSTEM = (
    "Return a JSON object with a questions array of 6 items. "
    "Each item has skillDimension (Reading, Writing, or Speaking), "
    "questionType (multiple_choice or short_answer), questionText, "
    "options (3 or 4 strings for multiple_choice, otherwise null), "
    "expectedAnswerRubric, acceptedAnswers (array of acceptable strings), "
    "and difficulty (1, 2, or 3). Cover every skill at least once. "
    "Speaking answers are written, not spoken. Use the learner context. "
    "Do not return star ratings."
)

_EVALUATION_SYSTEM = (
    "Return a JSON object with an evaluations array. Include one item for every question. "
    "Each item has questionId, score (a number from 0 to 100), and notes "
    "(one or two sentences). Do not reveal the rubric in the notes. Do not return star ratings."
)


class LlmAssessmentGenerator:
    def __init__(self, llm, settings: Settings):
        self.llm = llm
        self.settings = settings

    def generate(self, context: dict) -> list[dict]:
        return call_json(
            self.llm,
            system=_QUESTION_SYSTEM,
            user=json.dumps(context, ensure_ascii=False),
            schema_name="assessment_questions",
            validate=validate_questions,
            attempts=self.settings.llm_max_retries,
            timeout_seconds=self.settings.llm_timeout_seconds,
        )

    def evaluate(self, items: list[dict]) -> list[dict]:
        question_ids = [item["id"] for item in items]
        return call_json(
            self.llm,
            system=_EVALUATION_SYSTEM,
            user=json.dumps({"items": items}, ensure_ascii=False),
            schema_name="assessment_evaluation",
            validate=lambda payload: validate_evaluations(payload, question_ids),
            attempts=self.settings.llm_max_retries,
            timeout_seconds=self.settings.llm_timeout_seconds,
        )
