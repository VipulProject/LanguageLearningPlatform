"""JSON schemas for OpenAI structured outputs. contracts.py still validates."""

from __future__ import annotations

_QUESTION_ITEM = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "skillDimension",
        "questionType",
        "questionText",
        "options",
        "expectedAnswerRubric",
        "acceptedAnswers",
        "difficulty",
    ],
    "properties": {
        "skillDimension": {"type": "string", "enum": ["Reading", "Writing", "Speaking"]},
        "questionType": {"type": "string", "enum": ["multiple_choice", "short_answer"]},
        "questionText": {"type": "string"},
        "options": {
            "anyOf": [
                {"type": "null"},
                {"type": "array", "items": {"type": "string"}},
            ]
        },
        "expectedAnswerRubric": {"type": "string"},
        "acceptedAnswers": {"type": "array", "items": {"type": "string"}},
        "difficulty": {"type": "integer", "enum": [1, 2, 3]},
    },
}

SCHEMAS = {
    "assessment_questions": {
        "type": "object",
        "additionalProperties": False,
        "required": ["questions"],
        "properties": {
            "questions": {
                "type": "array",
                "minItems": 4,
                "maxItems": 8,
                "items": _QUESTION_ITEM,
            }
        },
    },
    "assessment_evaluation": {
        "type": "object",
        "additionalProperties": False,
        "required": ["evaluations"],
        "properties": {
            "evaluations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["questionId", "score", "notes"],
                    "properties": {
                        "questionId": {"type": "string"},
                        "score": {"type": "number"},
                        "notes": {"type": "string"},
                    },
                },
            }
        },
    },
    "rag_answer": {
        "type": "object",
        "additionalProperties": False,
        "required": ["answer", "citationIds"],
        "properties": {
            "answer": {"type": "string"},
            "citationIds": {"type": "array", "items": {"type": "string"}},
        },
    },
}

_OBJECT_KEYS = {
    "assessment_questions": "questions",
    "assessment_evaluation": "evaluations",
    "rag_answer": "answer",
}

_ARRAY_KEYS = {
    "assessment_questions": "questions",
    "assessment_evaluation": "evaluations",
}


def response_format(schema_name: str) -> dict:
    schema = SCHEMAS.get(schema_name)
    if schema is None:
        return {"type": "json_object"}
    return {
        "type": "json_schema",
        "json_schema": {
            "name": schema_name,
            "strict": True,
            "schema": schema,
        },
    }


def normalize_model_payload(payload, schema_name: str):
    """Unwrap a list or a single nested object. Field rules stay in the validators."""
    expected = _OBJECT_KEYS.get(schema_name)
    array_key = _ARRAY_KEYS.get(schema_name)
    if isinstance(payload, list) and array_key:
        return {array_key: payload}
    if not isinstance(payload, dict) or not expected:
        return payload
    if expected in payload:
        return payload
    if len(payload) == 1:
        inner = next(iter(payload.values()))
        if isinstance(inner, dict) and expected in inner:
            return inner
        if array_key and isinstance(inner, list):
            return {array_key: inner}
    return payload
