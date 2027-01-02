"""Assessment generation and evaluation. Both go through ILLMService."""

from __future__ import annotations

import json

from app.ai.contracts import validate_evaluations, validate_questions
from app.ai.json_call import call_json
from app.config import Settings

_QUESTION_SYSTEM = (
    "Return only one JSON object that matches this schema. Do not add keys. "
    "Do not wrap the object in markdown or in another object. "
    '{"questions":[{'
    '"skillDimension":"Reading"|"Writing"|"Speaking",'
    '"questionType":"multiple_choice"|"short_answer",'
    '"questionText":string of 8 to 500 characters,'
    '"options":array of 3 or 4 unique strings when questionType is multiple_choice, otherwise null,'
    '"expectedAnswerRubric":string of 1 to 300 characters,'
    '"acceptedAnswers":array of 1 to 8 strings,'
    '"difficulty":1|2|3'
    "}]}. "
    "Return exactly 6 questions. Cover Reading, Writing, and Speaking at least once each. "
    "Use those exact skillDimension and questionType spellings. "
    "For multiple_choice, expectedAnswerRubric must be exactly one of the option strings. "
    "acceptedAnswers must include expectedAnswerRubric. "
    "For short_answer, options must be null. "
    "Speaking answers are written, not spoken. Use the learner context. "
    "Do not return star ratings. "
    "Example: "
    '{"questions":['
    '{"skillDimension":"Reading","questionType":"multiple_choice",'
    '"questionText":"Which greeting did the lesson use?",'
    '"options":["Hola","Adios","Gracias"],'
    '"expectedAnswerRubric":"Hola","acceptedAnswers":["Hola"],"difficulty":1},'
    '{"skillDimension":"Reading","questionType":"multiple_choice",'
    '"questionText":"Which word means please?",'
    '"options":["Por favor","De nada","Buenas noches"],'
    '"expectedAnswerRubric":"Por favor","acceptedAnswers":["Por favor"],"difficulty":2},'
    '{"skillDimension":"Writing","questionType":"short_answer",'
    '"questionText":"Type the Spanish word for hello.",'
    '"options":null,"expectedAnswerRubric":"Hola","acceptedAnswers":["Hola"],"difficulty":1},'
    '{"skillDimension":"Writing","questionType":"short_answer",'
    '"questionText":"Type the title of one lesson you completed.",'
    '"options":null,"expectedAnswerRubric":"Hello and goodbye",'
    '"acceptedAnswers":["Hello and goodbye"],"difficulty":2},'
    '{"skillDimension":"Speaking","questionType":"short_answer",'
    '"questionText":"Speaking is written here. Type a short hello you would say.",'
    '"options":null,"expectedAnswerRubric":"Hola","acceptedAnswers":["Hola"],"difficulty":2},'
    '{"skillDimension":"Speaking","questionType":"short_answer",'
    '"questionText":"Type one sentence you would say after this course.",'
    '"options":null,"expectedAnswerRubric":"First Conversations",'
    '"acceptedAnswers":["First Conversations"],"difficulty":2}'
    "]}"
)

_EVALUATION_SYSTEM = (
    "Return only one JSON object that matches this schema. Do not add keys. "
    '{"evaluations":[{"questionId":string,"score":number from 0 to 100,"notes":string}]}. '
    "Include one item for every question, using the given question ids. "
    "notes is one or two sentences. Do not reveal the rubric in the notes. "
    "Do not return star ratings. "
    "Example: "
    '{"evaluations":[{"questionId":"q1","score":100,'
    '"notes":"The submitted answer matches the expected response."}]}'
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
