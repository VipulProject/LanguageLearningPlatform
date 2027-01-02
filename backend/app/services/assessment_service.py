"""Final assessment for one course. Ratings are mapped here, not by the model."""

from __future__ import annotations

import logging
from datetime import timedelta

from app.ai.errors import MODEL_RETRY_MESSAGE
from app.constants import (
    ASSESSMENT_ABANDON_SECONDS,
    ASSESSMENT_COMPLETED,
    ASSESSMENT_GENERATING,
    ASSESSMENT_READY,
    ASSESSMENT_SCORING,
    LEVELS,
    MULTIPLE_CHOICE,
    PRACTICE_GATE_PERCENT,
)
from app.db import transaction
from app.errors import AppError
from app.locks import named_lock
from app.models.assessment import Assessment, AssessmentQuestion, AssessmentResponse, AssessmentResult
from app.models.base import utcnow
from app.repositories.assessment import AssessmentRepository
from app.repositories.learning import LearningRepository
from app.repositories.practice import PracticeRepository
from app.serialize import iso
from app.services.access import require_course
from app.services.learner_context import bound_context, clip
from app.services.progress_reader import ProgressReader
from app.services.rating import map_ratings, result_summary
from app.validation import validation_error

logger = logging.getLogger("lumen.ai")


def _next_level(level: str) -> str | None:
    index = LEVELS.index(level)
    if index + 1 >= len(LEVELS):
        return None
    return LEVELS[index + 1]


def _ordered(questions: list[AssessmentQuestion]) -> list[AssessmentQuestion]:
    def key(question: AssessmentQuestion):
        meta = question.GenerationMetadata or {}
        return (meta.get("order", 0), question.Created, question.Id)

    return sorted(questions, key=key)


def _age_seconds(stamp) -> float:
    if stamp is None:
        return ASSESSMENT_ABANDON_SECONDS + 1
    return (utcnow() - stamp).total_seconds()


class AssessmentService:
    def __init__(self, learning=None, practice=None, assessments=None, generator=None):
        self.learning = learning or LearningRepository()
        self.practice = practice or PracticeRepository()
        self.assessments = assessments or AssessmentRepository()
        self.generator = generator

    def _generator(self):
        if self.generator is None:
            from app.ai.factory import build_assessment_generator

            self.generator = build_assessment_generator()
        return self.generator

    def _reader(self) -> ProgressReader:
        return ProgressReader(self.learning, self.practice)

    def list_for_user(self, user_id: str) -> dict:
        with transaction():
            courses = []
            for _enrollment, language in self.learning.list_enrollments(user_id):
                for course in self.learning.list_courses(language.Id):
                    if course.Level not in self._visible(user_id, language.Id):
                        continue
                    overview = self._overview(user_id, course, language)
                    courses.append(overview)
        return {"courses": courses}

    def get_overview(self, user_id: str, course_id: str) -> dict:
        with transaction():
            course = require_course(user_id, course_id)
            language = self.learning.get_language(course.LanguageId)
            return self._overview(user_id, course, language)

    def list_history(self, user_id: str, course_id: str) -> dict:
        with transaction():
            course = require_course(user_id, course_id)
            language = self.learning.get_language(course.LanguageId)
            return {
                "courseId": course.Id,
                "title": course.Title,
                "history": self._history_rows(user_id, course, language),
            }

    def start(self, user_id: str, course_id: str) -> tuple[dict, int]:
        with named_lock(f"assessment:{user_id}:{course_id}"):
            with transaction():
                course = require_course(user_id, course_id)
                language = self.learning.get_language(course.LanguageId)
                existing = self._reclaim_stale(self.assessments.latest_for_course(user_id, course.Id))
                if existing is not None and existing.Status in {ASSESSMENT_READY, ASSESSMENT_SCORING}:
                    if existing.Status == ASSESSMENT_SCORING:
                        raise AppError(
                            "This assessment is being scored. Try again in a moment.",
                            status=409,
                            code="busy",
                        )
                    return self._questions_or_result(existing, course, language), 200
                if existing is not None and existing.Status == ASSESSMENT_GENERATING:
                    raise AppError(
                        "This assessment is already being prepared. Try again in a moment.",
                        status=409,
                        code="busy",
                    )
                gate = self._gate(user_id, course)
                if existing is not None and existing.Status == ASSESSMENT_COMPLETED and not gate["retakeOpen"]:
                    raise AppError(
                        "Retake stays closed until mandatory review practice reaches 70%.",
                        status=403,
                        code="retake_locked",
                    )
                if not gate["open"]:
                    raise AppError(
                        gate["reasons"][0] if gate["reasons"] else "This assessment is locked.",
                        status=403,
                        code="assessment_locked",
                    )
                assessment = self.assessments.add(
                    Assessment(UserId=user_id, CourseId=course.Id, Status=ASSESSMENT_GENERATING)
                )
                assessment_id = assessment.Id
                context = self._context(user_id, course, language)
            try:
                questions = self._generate(context)
            except Exception:
                with transaction():
                    stale = self.assessments.get(assessment_id)
                    if stale is not None and stale.Status == ASSESSMENT_GENERATING:
                        self.assessments.soft_delete(stale)
                raise
            fallback = bool(getattr(self._generator(), "used_fallback", False))
            with transaction():
                course = require_course(user_id, course_id)
                language = self.learning.get_language(course.LanguageId)
                assessment = self.assessments.get(assessment_id)
                if assessment is None:
                    latest = self.assessments.latest_for_course(user_id, course.Id)
                    if latest is not None:
                        return self._questions_or_result(latest, course, language), 200
                    raise AppError("Assessment not found.", status=404, code="not_found")
                if assessment.Status == ASSESSMENT_READY:
                    return self._question_payload(
                        assessment, self.assessments.list_questions(assessment.Id), course, language
                    ), 200
                stamp = utcnow()
                provider = "preview-fallback" if fallback else self._provider_name()
                for index, question in enumerate(questions):
                    self.assessments.add(
                        AssessmentQuestion(
                            AssessmentId=assessment.Id,
                            SkillDimension=question["skillDimension"],
                            QuestionType=question["questionType"],
                            QuestionText=question["questionText"],
                            Options=question["options"],
                            ExpectedAnswerRubric=question["expectedAnswerRubric"],
                            Difficulty=question["difficulty"],
                            GenerationMetadata={
                                "order": index,
                                "provider": provider,
                                "fallback": fallback,
                                "acceptedAnswers": question["acceptedAnswers"],
                            },
                            Created=stamp + timedelta(microseconds=index),
                        )
                    )
                assessment.Status = ASSESSMENT_READY
                self.assessments.touch(assessment)
                stored = self.assessments.list_questions(assessment.Id)
                body = self._question_payload(assessment, stored, course, language)
            return body, 201

    def submit(self, user_id: str, course_id: str, payload: dict) -> dict:
        answers = self._parse_answers(payload)
        with named_lock(f"assessment:{user_id}:{course_id}"):
            with transaction():
                course = require_course(user_id, course_id)
                language = self.learning.get_language(course.LanguageId)
                assessment = self._own_assessment(user_id, course.Id, payload.get("assessmentId"))
                if assessment.Status == ASSESSMENT_COMPLETED:
                    return self._result_payload(assessment, course, language)
                assessment = self._reclaim_stale(assessment) or assessment
                if assessment.Status == ASSESSMENT_SCORING:
                    raise AppError(
                        "This assessment is being scored. Try again in a moment.",
                        status=409,
                        code="busy",
                    )
                if assessment.Status != ASSESSMENT_READY:
                    raise AppError("This assessment is not ready to score.", status=409, code="conflict")
                questions = _ordered(self.assessments.list_questions(assessment.Id))
                items = self._evaluation_items(questions, answers)
                assessment.Status = ASSESSMENT_SCORING
                self.assessments.touch(assessment)
                assessment_id = assessment.Id
            try:
                evaluations = self._evaluate(items)
            except Exception:
                with transaction():
                    current = self.assessments.get(assessment_id)
                    if current is not None and current.Status == ASSESSMENT_SCORING:
                        current.Status = ASSESSMENT_READY
                        self.assessments.touch(current)
                raise
            by_id = {row["questionId"]: row for row in evaluations}
            fallback = bool(getattr(self._generator(), "used_fallback", False))
            with transaction():
                course = require_course(user_id, course_id)
                language = self.learning.get_language(course.LanguageId)
                assessment = self.assessments.get(assessment_id)
                if assessment is None or assessment.UserId != user_id or assessment.CourseId != course.Id:
                    raise AppError("Assessment not found.", status=404, code="not_found")
                if assessment.Status == ASSESSMENT_COMPLETED:
                    return self._result_payload(assessment, course, language)
                questions = _ordered(self.assessments.list_questions(assessment.Id))
                existing_responses = {
                    row.AssessmentQuestionId: row for row in self.assessments.list_responses(assessment.Id)
                }
                scored = []
                for question in questions:
                    row = by_id[question.Id]
                    if question.Id not in existing_responses:
                        self.assessments.add(
                            AssessmentResponse(
                                AssessmentId=assessment.Id,
                                AssessmentQuestionId=question.Id,
                                UserId=user_id,
                                SubmittedAnswer=answers[question.Id],
                                Score=row["score"],
                                EvaluationNotes=row["notes"],
                            )
                        )
                    scored.append((question.SkillDimension, row["score"]))
                ratings = map_ratings(scored)
                if self.assessments.get_result(assessment.Id) is None:
                    self.assessments.add(
                        AssessmentResult(
                            AssessmentId=assessment.Id,
                            UserId=user_id,
                            OverallRating=ratings["overall"],
                            ReadingRating=ratings["reading"],
                            WritingRating=ratings["writing"],
                            SpeakingRating=ratings["speaking"],
                            PassedForNextLevel=ratings["passed"],
                        )
                    )
                assessment.Status = ASSESSMENT_COMPLETED
                self.assessments.touch(assessment)
                body = self._result_payload(assessment, course, language)
                body["fallback"] = fallback
                return body

    def get_result(self, user_id: str, course_id: str) -> dict:
        with transaction():
            course = require_course(user_id, course_id)
            language = self.learning.get_language(course.LanguageId)
            completed = [
                row
                for row in self.assessments.list_for_course(user_id, course.Id)
                if row.Status == ASSESSMENT_COMPLETED
            ]
            if not completed:
                raise AppError("No assessment result is on record yet.", status=404, code="not_found")
            payload = self._result_payload(completed[0], course, language)
            payload["history"] = self._history_rows(user_id, course, language)
            payload["gate"] = self._gate(user_id, course)
            return payload

    def _reclaim_stale(self, assessment: Assessment | None) -> Assessment | None:
        if assessment is None:
            return None
        stamp = assessment.Updated or assessment.Created
        if assessment.Status == ASSESSMENT_GENERATING and _age_seconds(stamp) >= ASSESSMENT_ABANDON_SECONDS:
            self.assessments.soft_delete(assessment)
            return None
        if assessment.Status == ASSESSMENT_SCORING and _age_seconds(stamp) >= ASSESSMENT_ABANDON_SECONDS:
            assessment.Status = ASSESSMENT_READY
            self.assessments.touch(assessment)
        return assessment

    def _generate(self, context: dict) -> list[dict]:
        try:
            return self._generator().generate(context)
        except AppError:
            raise
        except Exception as exc:
            logger.info("Assessment generation failed (%s)", exc.__class__.__name__)
            raise AppError(MODEL_RETRY_MESSAGE, status=502, code="model_output") from None

    def _evaluate(self, items: list[dict]) -> list[dict]:
        try:
            return self._generator().evaluate(items)
        except AppError:
            raise
        except Exception as exc:
            logger.info("Assessment evaluation failed (%s)", exc.__class__.__name__)
            raise AppError(MODEL_RETRY_MESSAGE, status=502, code="model_output") from None

    def _provider_name(self) -> str:
        from app.config import current_settings

        return current_settings().llm_provider

    def _visible(self, user_id: str, language_id: str) -> set[str]:
        from app.services.access import passed_level_set
        from app.services.level_gate import visible_levels

        return visible_levels(passed_level_set(user_id, language_id))

    def _overview(self, user_id: str, course, language) -> dict:
        assessment = self._reclaim_stale(self.assessments.latest_for_course(user_id, course.Id))
        result = None
        status = None
        questions = None
        if assessment is not None:
            status = assessment.Status
            if assessment.Status == ASSESSMENT_COMPLETED:
                stored = self.assessments.get_result(assessment.Id)
                if stored is not None:
                    result = {"ratings": self._rating_body(stored, course.Level)}
            elif assessment.Status in {ASSESSMENT_READY, ASSESSMENT_SCORING}:
                questions = self._question_payload(
                    assessment, self.assessments.list_questions(assessment.Id), course, language
                )["questions"]
        gate = self._gate(user_id, course)
        return {
            "courseId": course.Id,
            "title": course.Title,
            "level": course.Level,
            "language": {"id": language.Id, "name": language.Name},
            "gate": gate,
            "assessment": None
            if assessment is None
            else {"id": assessment.Id, "status": status},
            "questions": questions,
            "result": result,
            "history": self._history_rows(user_id, course, language),
        }

    def _history_rows(self, user_id: str, course, language) -> list[dict]:
        rows = []
        for assessment in self.assessments.list_for_course(user_id, course.Id):
            if assessment.Status not in {ASSESSMENT_READY, ASSESSMENT_SCORING, ASSESSMENT_COMPLETED}:
                continue
            stored = self.assessments.get_result(assessment.Id)
            rows.append(
                {
                    "id": assessment.Id,
                    "status": assessment.Status,
                    "created": iso(assessment.Created),
                    "completed": iso(assessment.Updated) if assessment.Status == ASSESSMENT_COMPLETED else None,
                    "ratings": None
                    if stored is None
                    else self._rating_body(stored, course.Level),
                    "course": {
                        "id": course.Id,
                        "title": course.Title,
                        "level": course.Level,
                        "language": {"id": language.Id, "name": language.Name},
                    },
                }
            )
        return rows

    def _course_questions(self, course_id: str):
        rows = self.learning.list_lessons_for_course(course_id)
        lesson_ids = [lesson.Id for lesson, _chapter in rows]
        return self.practice.list_for_lessons(lesson_ids)

    def _review_state(self, user_id: str, course) -> dict:
        completed = [
            row
            for row in self.assessments.list_for_course(user_id, course.Id)
            if row.Status == ASSESSMENT_COMPLETED
        ]
        latest_completed = completed[0] if completed else None
        result = self.assessments.get_result(latest_completed.Id) if latest_completed else None
        failed = bool(result is not None and result.OverallRating < 3)
        sitting_percent = 0
        sitting_complete = False
        sitting_answered = 0
        sitting_correct = 0
        if failed and latest_completed is not None:
            cutoff = latest_completed.Updated or latest_completed.Created
            questions = self._course_questions(course.Id)
            attempts = [
                attempt
                for attempt in self.practice.list_attempts_for_questions(
                    user_id, [question.Id for question in questions]
                )
                if attempt.AttemptDate > cutoff
            ]
            sitting_answered = len(attempts)
            sitting_correct = sum(1 for attempt in attempts if attempt.IsCorrect)
            answered_ids = {attempt.PracticeQuestionId for attempt in attempts}
            sitting_complete = bool(questions) and answered_ids == {question.Id for question in questions}
            if sitting_answered:
                sitting_percent = int(round((sitting_correct * 100) / sitting_answered))
        sitting_met = (not failed) or (sitting_complete and sitting_percent >= PRACTICE_GATE_PERCENT)
        return {
            "required": failed,
            "sittingPercent": sitting_percent,
            "sittingRequired": PRACTICE_GATE_PERCENT,
            "sittingComplete": sitting_complete,
            "sittingAnswered": sitting_answered,
            "sittingCorrect": sitting_correct,
            "sittingMet": sitting_met,
            "retakeOpen": (not failed) or sitting_met,
        }

    def _gate(self, user_id: str, course) -> dict:
        rows = self.learning.list_lessons_for_course(course.Id)
        lessons = [lesson for lesson, _chapter in rows]
        lesson_ids = [lesson.Id for lesson in lessons]
        snapshot = self._reader().collect(user_id, lesson_ids)
        questions = self.practice.list_for_lessons(lesson_ids)
        attempts = self.practice.list_attempts_for_questions(user_id, [question.Id for question in questions])
        latest = {}
        for attempt in attempts:
            latest.setdefault(attempt.PracticeQuestionId, attempt)
        if questions:
            correct = sum(1 for question in questions if latest.get(question.Id) and latest[question.Id].IsCorrect)
            percent = int(round((correct * 100) / len(questions)))
        else:
            percent = 0
        lessons_met = bool(lessons) and all(snapshot.by_lesson[lesson.Id].is_completed for lesson in lessons)
        practice_met = bool(questions) and percent >= PRACTICE_GATE_PERCENT
        review = self._review_state(user_id, course)
        reasons = []
        if not lessons_met:
            reasons.append("Complete every lesson in this course.")
        if not practice_met:
            reasons.append("Score at least 70% on the latest answer for each practice question.")
        if review["required"] and not review["sittingMet"]:
            reasons.append(
                "Mandatory review: complete a new practice sitting on this course and score at least 70% before a retake."
            )
        open_gate = lessons_met and practice_met and review["retakeOpen"]
        return {
            "lessonsComplete": lessons_met,
            "lessonsCompleted": snapshot.lessons_completed,
            "lessonsTotal": len(lessons),
            "practicePercent": percent,
            "practiceRequired": PRACTICE_GATE_PERCENT,
            "practiceMet": practice_met,
            "reviewRequired": review["required"],
            "reviewSittingPercent": review["sittingPercent"],
            "reviewSittingComplete": review["sittingComplete"],
            "reviewSittingMet": review["sittingMet"],
            "retakeOpen": review["retakeOpen"] and lessons_met and practice_met,
            "open": open_gate,
            "reasons": reasons,
        }

    def _context(self, user_id: str, course, language) -> dict:
        rows = self.learning.list_lessons_for_course(course.Id)
        lesson_titles = {lesson.Id: lesson.Title for lesson, _chapter in rows}
        questions = self.practice.list_for_lessons(list(lesson_titles))
        by_id = {question.Id: question for question in questions}
        attempts = self.practice.list_attempts_for_questions(user_id, list(by_id))
        recent = []
        for attempt in attempts:
            question = by_id.get(attempt.PracticeQuestionId)
            if question is None:
                continue
            recent.append(
                {
                    "lesson": clip(lesson_titles.get(question.LessonId, ""), 80),
                    "question": clip(question.QuestionText, 180),
                    "submitted": clip(attempt.SubmittedAnswer, 120),
                    "correct": bool(attempt.IsCorrect),
                    "expected": clip(question.ExpectedAnswer or "", 80),
                }
            )
        return bound_context(
            {
                "language": language.Name,
                "level": course.Level,
                "courseTitle": course.Title,
                "lessonTitles": [lesson.Title for lesson, _chapter in rows],
                "recentAttempts": recent,
            }
        )

    def _questions_or_result(self, assessment, course, language) -> dict:
        if assessment.Status == ASSESSMENT_COMPLETED:
            return self._result_payload(assessment, course, language)
        return self._question_payload(assessment, self.assessments.list_questions(assessment.Id), course, language)

    def _question_payload(self, assessment, questions, course, language) -> dict:
        ordered = _ordered(questions)
        fallback = any((question.GenerationMetadata or {}).get("fallback") for question in ordered)
        return {
            "assessmentId": assessment.Id,
            "status": assessment.Status,
            "fallback": fallback,
            "course": {
                "id": course.Id,
                "title": course.Title,
                "level": course.Level,
                "language": {"id": language.Id, "name": language.Name},
            },
            "questions": [
                {
                    "id": question.Id,
                    "skillDimension": question.SkillDimension,
                    "questionType": question.QuestionType,
                    "questionText": question.QuestionText,
                    "options": question.Options if question.QuestionType == MULTIPLE_CHOICE else None,
                    "difficulty": question.Difficulty,
                }
                for question in ordered
            ],
        }

    def _own_assessment(self, user_id: str, course_id: str, raw_id) -> Assessment:
        from app.validation import parse_id

        assessment_id = parse_id(raw_id, "assessment")
        assessment = self.assessments.get(assessment_id)
        if assessment is None or assessment.UserId != user_id or assessment.CourseId != course_id:
            raise AppError("Assessment not found.", status=404, code="not_found")
        return assessment

    def _parse_answers(self, payload: dict) -> dict[str, str]:
        raw_answers = payload.get("answers")
        fields = {}
        if not isinstance(raw_answers, list) or not raw_answers:
            fields["answers"] = "Answer every question before submitting."
            raise validation_error(fields)
        answers = {}
        for index, item in enumerate(raw_answers):
            if not isinstance(item, dict):
                fields[f"answers.{index}"] = "Enter an answer."
                continue
            question_id = str(item.get("questionId") or "")
            submitted = item.get("submittedAnswer")
            if not question_id:
                fields[f"answers.{index}.questionId"] = "Choose a question."
            if not isinstance(submitted, str) or not submitted.strip() or len(submitted.strip()) > 500:
                fields[f"answers.{index}.submittedAnswer"] = "Enter an answer of 1 to 500 characters."
            elif question_id:
                if question_id in answers:
                    fields[f"answers.{index}.questionId"] = "Answer each question once."
                else:
                    answers[question_id] = submitted.strip()
        if fields:
            raise validation_error(fields)
        return answers

    def _evaluation_items(self, questions, answers: dict[str, str]) -> list[dict]:
        if set(answers) != {question.Id for question in questions}:
            raise validation_error({"answers": "Answer every question before submitting."})
        items = []
        for question in questions:
            submitted = answers[question.Id]
            options = question.Options if isinstance(question.Options, list) else []
            if question.QuestionType == MULTIPLE_CHOICE and submitted not in options:
                raise validation_error({"answers": "Choose one of the given answers."})
            meta = question.GenerationMetadata or {}
            accepted = meta.get("acceptedAnswers") if isinstance(meta.get("acceptedAnswers"), list) else None
            items.append(
                {
                    "id": question.Id,
                    "skillDimension": question.SkillDimension,
                    "questionType": question.QuestionType,
                    "questionText": question.QuestionText,
                    "expectedAnswerRubric": question.ExpectedAnswerRubric or "",
                    "acceptedAnswers": accepted or [question.ExpectedAnswerRubric or ""],
                    "submittedAnswer": submitted,
                }
            )
        return items

    def _rating_body(self, result: AssessmentResult, level: str) -> dict:
        ratings = {
            "overall": result.OverallRating,
            "reading": result.ReadingRating,
            "writing": result.WritingRating,
            "speaking": result.SpeakingRating,
            "passed": bool(result.PassedForNextLevel),
        }
        next_level = _next_level(level) if ratings["passed"] else None
        return {**ratings, "nextLevel": next_level, "summary": result_summary(ratings, next_level)}

    def _result_payload(self, assessment, course, language) -> dict:
        result = self.assessments.get_result(assessment.Id)
        if result is None:
            raise AppError("No assessment result is on record yet.", status=404, code="not_found")
        questions = _ordered(self.assessments.list_questions(assessment.Id))
        responses = {row.AssessmentQuestionId: row for row in self.assessments.list_responses(assessment.Id)}
        ratings = self._rating_body(result, course.Level)
        return {
            "assessmentId": assessment.Id,
            "status": assessment.Status,
            "course": {
                "id": course.Id,
                "title": course.Title,
                "level": course.Level,
                "language": {"id": language.Id, "name": language.Name},
            },
            "ratings": ratings,
            "questions": [
                {
                    "id": question.Id,
                    "skillDimension": question.SkillDimension,
                    "questionText": question.QuestionText,
                    "submittedAnswer": responses[question.Id].SubmittedAnswer if question.Id in responses else "",
                    "score": responses[question.Id].Score if question.Id in responses else None,
                    "notes": responses[question.Id].EvaluationNotes if question.Id in responses else "",
                }
                for question in questions
            ],
        }
