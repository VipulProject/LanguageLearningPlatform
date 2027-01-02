"""Score practice from the database and record every attempt."""

import uuid

from app.constants import MAX_ATTEMPTS_PER_QUESTION, MULTIPLE_CHOICE
from app.db import transaction
from app.errors import AppError
from app.locks import named_lock
from app.models.base import utcnow
from app.models.learning import LearningProgress, PracticeAttempt
from app.repositories.learning import LearningRepository
from app.repositories.practice import PracticeRepository
from app.scoring import score_answer
from app.serialize import iso
from app.services.access import require_lesson
from app.services.progress_reader import ProgressReader


def _latest_attempts(attempts) -> dict:
    latest = {}
    for attempt in attempts:
        latest.setdefault(attempt.PracticeQuestionId, attempt)
    return latest


def question_payload(question, last_attempt) -> dict:
    payload = {
        "id": question.Id,
        "questionType": question.QuestionType,
        "questionText": question.QuestionText,
        "options": question.Options if question.QuestionType == MULTIPLE_CHOICE else None,
        "difficultyIndex": question.DifficultyIndex,
        "mediaUrl": question.MediaUrl,
        "mediaStartOffset": question.MediaStartOffset,
        "mediaEndOffset": question.MediaEndOffset,
        "subtitlesUrl": question.SubtitlesUrl,
        "lastAttempt": None,
    }
    if last_attempt is not None:
        payload["lastAttempt"] = {
            "submittedAnswer": last_attempt.SubmittedAnswer,
            "isCorrect": bool(last_attempt.IsCorrect),
            "attemptDate": iso(last_attempt.AttemptDate),
        }
    return payload


class PracticeService:
    def __init__(self, learning: LearningRepository | None = None, practice: PracticeRepository | None = None):
        self.learning = learning or LearningRepository()
        self.practice = practice or PracticeRepository()

    def list_questions(self, user_id: str, lesson_id: str) -> dict:
        with transaction():
            require_lesson(user_id, lesson_id)
            questions = self.practice.list_for_lessons([lesson_id])
            attempts = self.practice.list_attempts_for_questions(user_id, [question.Id for question in questions])
            latest = _latest_attempts(attempts)
            snapshot = ProgressReader(self.learning, self.practice).collect(user_id, [lesson_id])
            stats = snapshot.by_lesson[lesson_id]
            return {
                "lessonId": lesson_id,
                "questionCount": stats.question_count,
                "attemptedCount": stats.attempted_count,
                "readyToComplete": stats.ready and not stats.is_completed,
                "questions": [question_payload(question, latest.get(question.Id)) for question in questions],
            }

    def submit_attempt(self, user_id: str, payload: dict) -> tuple[dict, int]:
        question_id = payload.get("practiceQuestionId")
        submitted = payload.get("submittedAnswer")
        fields = {}
        try:
            question_id = str(uuid.UUID(str(question_id)))
        except (ValueError, TypeError, AttributeError):
            fields["practiceQuestionId"] = "Choose a practice question."
        if not isinstance(submitted, str) or not submitted.strip() or len(submitted.strip()) > 500:
            fields["submittedAnswer"] = "Enter an answer of 1 to 500 characters."
        if fields:
            raise AppError("Please check the highlighted fields.", status=400, code="validation_error", fields=fields)
        submitted = submitted.strip()

        with named_lock(f"practice:{user_id}:{question_id}"):
            with transaction():
                question = self.practice.get_question(question_id)
                if question is None:
                    raise AppError("Question not found.", status=404, code="not_found")
                require_lesson(user_id, question.LessonId)
                if self.practice.count_attempts(user_id, question.Id) >= MAX_ATTEMPTS_PER_QUESTION:
                    raise AppError(
                        "This question already has the maximum number of practice attempts.",
                        status=400,
                        code="attempt_limit",
                    )
                correct = score_answer(question, submitted)
                attempt = self.practice.add(
                    PracticeAttempt(
                        UserId=user_id,
                        PracticeQuestionId=question.Id,
                        SubmittedAnswer=submitted,
                        IsCorrect=correct,
                        AttemptDate=utcnow(),
                    )
                )
                snapshot = ProgressReader(self.learning, self.practice).collect(user_id, [question.LessonId])
                stats = snapshot.by_lesson[question.LessonId]
                body = {
                    "attempt": {
                        "id": attempt.Id,
                        "practiceQuestionId": question.Id,
                        "submittedAnswer": submitted,
                        "isCorrect": correct,
                        "expectedAnswer": question.ExpectedAnswer,
                        "attemptDate": iso(attempt.AttemptDate),
                    },
                    "questionCount": stats.question_count,
                    "attemptedCount": stats.attempted_count,
                    "readyToComplete": stats.ready and not stats.is_completed,
                }
        return body, 201

    def complete_lesson(self, user_id: str, lesson_id: str) -> dict:
        with named_lock(f"progress:{user_id}:{lesson_id}"):
            try:
                with transaction():
                    lesson, _chapter, _course = require_lesson(user_id, lesson_id)
                    snapshot = ProgressReader(self.learning, self.practice).collect(user_id, [lesson.Id])
                    stats = snapshot.by_lesson[lesson.Id]
                    existing = self.learning.get_progress(user_id, lesson.Id)
                    if existing and existing.IsCompleted:
                        completed_at = existing.CompletedAt
                    else:
                        if not stats.ready:
                            raise AppError(
                                "Answer every practice question once before completing the lesson.",
                                status=400,
                                code="lesson_not_ready",
                            )
                        if existing is None:
                            existing = self.learning.add(
                                LearningProgress(
                                    UserId=user_id,
                                    LessonId=lesson.Id,
                                    IsCompleted=True,
                                    CompletedAt=utcnow(),
                                )
                            )
                        else:
                            existing.IsCompleted = True
                            existing.CompletedAt = utcnow()
                            self.learning.touch(existing)
                        completed_at = existing.CompletedAt
                    return {
                        "lessonId": lesson.Id,
                        "isCompleted": True,
                        "completedAt": iso(completed_at),
                    }
            except AppError as exc:
                if exc.code != "conflict":
                    raise
                with transaction():
                    existing = self.learning.get_progress(user_id, lesson_id)
                    if existing is None or not existing.IsCompleted:
                        raise
                    return {
                        "lessonId": lesson_id,
                        "isCompleted": True,
                        "completedAt": iso(existing.CompletedAt),
                    }
