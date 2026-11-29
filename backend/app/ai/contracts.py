"""Strict shapes for model JSON. Invalid payloads are rejected before they are stored."""

from __future__ import annotations

from app.constants import MULTIPLE_CHOICE, QUESTION_TYPES, SHORT_ANSWER, SKILLS


def _text(value, low: int, high: int) -> str:
    if not isinstance(value, str):
        raise ValueError("text")
    cleaned = " ".join(value.split())
    if not low <= len(cleaned) <= high:
        raise ValueError("text length")
    return cleaned


def validate_questions(payload: dict) -> list[dict]:
    if not isinstance(payload, dict):
        raise ValueError("object")
    questions = payload.get("questions")
    if not isinstance(questions, list) or not 4 <= len(questions) <= 8:
        raise ValueError("questions")
    cleaned = []
    seen_skills = set()
    for item in questions:
        if not isinstance(item, dict):
            raise ValueError("question")
        skill = item.get("skillDimension")
        question_type = item.get("questionType")
        if skill not in SKILLS or question_type not in QUESTION_TYPES:
            raise ValueError("question kind")
        rubric = _text(item.get("expectedAnswerRubric"), 1, 300)
        options = None
        if question_type == MULTIPLE_CHOICE:
            raw_options = item.get("options")
            if not isinstance(raw_options, list) or not 3 <= len(raw_options) <= 4:
                raise ValueError("options")
            options = [_text(option, 1, 200) for option in raw_options]
            if len(set(options)) != len(options) or rubric not in options:
                raise ValueError("options")
        elif question_type == SHORT_ANSWER and item.get("options") not in (None, []):
            raise ValueError("options")
        difficulty = item.get("difficulty", 2)
        if difficulty not in (1, 2, 3):
            difficulty = 2
        accepted = item.get("acceptedAnswers")
        if accepted is None:
            accepted_answers = [rubric]
        elif isinstance(accepted, list) and 1 <= len(accepted) <= 8:
            accepted_answers = []
            for answer in accepted:
                text = _text(answer, 1, 300)
                if text not in accepted_answers:
                    accepted_answers.append(text)
            if rubric not in accepted_answers:
                accepted_answers.insert(0, rubric)
        else:
            raise ValueError("accepted")
        seen_skills.add(skill)
        cleaned.append(
            {
                "skillDimension": skill,
                "questionType": question_type,
                "questionText": _text(item.get("questionText"), 8, 500),
                "options": options,
                "expectedAnswerRubric": rubric,
                "acceptedAnswers": accepted_answers,
                "difficulty": difficulty,
            }
        )
    if set(SKILLS) - seen_skills:
        raise ValueError("skills")
    return cleaned


def validate_evaluations(payload: dict, question_ids: list[str]) -> list[dict]:
    if not isinstance(payload, dict):
        raise ValueError("object")
    rows = payload.get("evaluations")
    if not isinstance(rows, list) or len(rows) != len(question_ids):
        raise ValueError("evaluations")
    expected = set(question_ids)
    found = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("evaluation")
        question_id = row.get("questionId")
        score = row.get("score")
        if question_id not in expected or question_id in found:
            raise ValueError("questionId")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= float(score) <= 100:
            raise ValueError("score")
        found[question_id] = {"questionId": question_id, "score": float(score), "notes": _text(row.get("notes"), 8, 600)}
    return [found[question_id] for question_id in question_ids]


def validate_rag_answer(payload: dict, allowed_ids: set[str]) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("object")
    answer = _text(payload.get("answer"), 8, 1200)
    citation_ids = payload.get("citationIds")
    if not isinstance(citation_ids, list) or len(citation_ids) > 3:
        raise ValueError("citations")
    cleaned = []
    for citation_id in citation_ids:
        if not isinstance(citation_id, str) or citation_id not in allowed_ids or citation_id in cleaned:
            raise ValueError("citation")
        cleaned.append(citation_id)
    return {"answer": answer, "citationIds": cleaned}
