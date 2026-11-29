"""Preview model. It returns structured JSON and does not call the network."""

from __future__ import annotations

import json

from app.constants import MULTIPLE_CHOICE, SHORT_ANSWER
from app.scoring import normalize_answer
from app.services.learner_context import clip


def _options(answer: str, pool: list[str]) -> list[str]:
    options = [answer]
    for item in pool:
        text = clip(item, 200)
        if text and text not in options:
            options.append(text)
        if len(options) == 3:
            return options
    for filler in ("A later lesson", "Not in this course", "A different language"):
        if filler not in options:
            options.append(filler)
        if len(options) == 3:
            break
    return options


def _generation(context: dict) -> dict:
    lessons = [clip(title, 200) for title in context.get("lessonTitles") or [] if clip(title, 200)]
    if not lessons:
        lessons = ["This course"]
    course = clip(str(context.get("courseTitle") or "this course"), 200)
    language = clip(str(context.get("language") or "the language"), 80)
    level = clip(str(context.get("level") or "this level"), 40)
    attempts = context.get("recentAttempts") or []
    missed = next((item for item in attempts if not item.get("correct") and item.get("expected")), None)
    pool = lessons + [clip(str(item.get("expected") or ""), 80) for item in attempts]
    reading_one = {
        "skillDimension": "Reading",
        "questionType": MULTIPLE_CHOICE,
        "questionText": f"Which lesson did you study in {course}?",
        "options": _options(lessons[0], lessons[1:] + pool),
        "expectedAnswerRubric": lessons[0],
        "acceptedAnswers": lessons[:],
        "difficulty": 1,
    }
    if missed and clip(str(missed.get("expected") or ""), 80):
        expected = clip(str(missed["expected"]), 80)
        prompt = clip(str(missed.get("question") or "Which answer fits the practice you missed?"), 420)
        question_text = prompt if prompt.endswith("?") else f"Choose the best answer. {prompt}"
        reading_two = {
            "skillDimension": "Reading",
            "questionType": MULTIPLE_CHOICE,
            "questionText": clip(question_text, 500),
            "options": _options(expected, pool),
            "expectedAnswerRubric": expected,
            "acceptedAnswers": [expected],
            "difficulty": 2,
        }
    else:
        second = lessons[1] if len(lessons) > 1 else lessons[0]
        reading_two = {
            "skillDimension": "Reading",
            "questionType": MULTIPLE_CHOICE,
            "questionText": f"Which title is also part of {course}?",
            "options": _options(second, lessons + pool),
            "expectedAnswerRubric": second,
            "acceptedAnswers": lessons[:],
            "difficulty": 2,
        }
    writing_course = {
        "skillDimension": "Writing",
        "questionType": SHORT_ANSWER,
        "questionText": f"Type the title of this {language} course.",
        "options": None,
        "expectedAnswerRubric": course,
        "acceptedAnswers": [course],
        "difficulty": 1,
    }
    writing_lesson = {
        "skillDimension": "Writing",
        "questionType": SHORT_ANSWER,
        "questionText": "Type the title of one lesson you completed in this course.",
        "options": None,
        "expectedAnswerRubric": lessons[0],
        "acceptedAnswers": lessons[:],
        "difficulty": 2,
    }
    greeting = clip(str((missed or {}).get("expected") or lessons[0]), 80)
    speaking_one = {
        "skillDimension": "Speaking",
        "questionType": SHORT_ANSWER,
        "questionText": (
            f"Speaking is written here. Type a short line you would say out loud in {language} "
            f"after studying {lessons[0]}."
        ),
        "options": None,
        "expectedAnswerRubric": greeting,
        "acceptedAnswers": [greeting, lessons[0]],
        "difficulty": 2,
    }
    speaking_two = {
        "skillDimension": "Speaking",
        "questionType": SHORT_ANSWER,
        "questionText": f"Type one sentence you would say to show you finished the {level} course {course}.",
        "options": None,
        "expectedAnswerRubric": course,
        "acceptedAnswers": [course, level],
        "difficulty": 2,
    }
    questions = [reading_one, reading_two, writing_course, writing_lesson, speaking_one, speaking_two]
    for question in questions:
        question["questionText"] = clip(question["questionText"], 500)
    return {"questions": questions}


def _score_text(item: dict) -> tuple[float, str]:
    submitted = item.get("submittedAnswer") or ""
    accepted = item.get("acceptedAnswers") or [item.get("expectedAnswerRubric") or ""]
    normalized = normalize_answer(submitted)
    if normalized and any(normalize_answer(str(answer)) == normalized for answer in accepted if answer):
        return 100, "That matches what this course practiced."
    rubric_tokens = set(normalize_answer(str(item.get("expectedAnswerRubric") or "")).split())
    submitted_tokens = set(normalized.split())
    if rubric_tokens and len(rubric_tokens & submitted_tokens) / len(rubric_tokens) >= 0.5:
        return 75, "That is close to the expected idea."
    if item.get("skillDimension") == "Speaking" and len(submitted.strip()) >= 12:
        return 60, "Speaking is scored from the written line. The idea is clear enough to count."
    return 30, "That does not match the expected answer yet."


def _evaluation(payload: dict) -> dict:
    rows = []
    for item in payload.get("items") or []:
        if item.get("questionType") == MULTIPLE_CHOICE:
            expected = item.get("expectedAnswerRubric") or ""
            if item.get("submittedAnswer") == expected:
                score, notes = 100, "That is the choice this question was looking for."
            else:
                score, notes = 30, "That choice does not match the expected answer."
        else:
            score, notes = _score_text(item)
        rows.append({"questionId": item.get("id"), "score": score, "notes": notes})
    return {"evaluations": rows}


def _rag(payload: dict) -> dict:
    chunks = payload.get("chunks") or []
    if not chunks:
        return {
            "answer": "No uploaded prep material was available for that question.",
            "citationIds": [],
        }
    top = chunks[0]
    excerpt = clip(str(top.get("text") or ""), 320)
    title = clip(str(top.get("title") or "the uploaded passage"), 120)
    return {
        "answer": (
            f"From {title}: {excerpt} "
            "This preview stays inside the uploaded prep material and is not a scored exam result."
        ),
        "citationIds": [top.get("id")],
    }


class MockLLMService:
    """Stand-in used when LLM_PROVIDER=mock. Swap it without changing routes."""

    def complete_json(self, *, system: str, user: str, schema_name: str, timeout_seconds: float) -> dict:
        del system, timeout_seconds
        try:
            payload = json.loads(user)
        except json.JSONDecodeError as exc:
            raise ValueError("preview input") from exc
        if schema_name == "assessment_questions":
            return _generation(payload)
        if schema_name == "assessment_evaluation":
            return _evaluation(payload)
        if schema_name == "rag_answer":
            return _rag(payload)
        raise ValueError("schema")
