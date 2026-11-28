"""Lesson and course progress assembled from practice rows and completion rows."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.repositories.learning import LearningRepository
from app.repositories.practice import PracticeRepository
from app.services.transcripts import parse_transcript


@dataclass
class LessonStats:
    question_count: int
    attempted_count: int
    is_completed: bool
    completed_at: datetime | None
    objective: str | None

    @property
    def ready(self) -> bool:
        return self.question_count == 0 or self.attempted_count == self.question_count


@dataclass
class ProgressSnapshot:
    by_lesson: dict[str, LessonStats]
    correct_attempts: int
    total_attempts: int

    @property
    def accuracy(self) -> int | None:
        if self.total_attempts == 0:
            return None
        return int(round((self.correct_attempts * 100) / self.total_attempts))

    @property
    def lessons_completed(self) -> int:
        return sum(1 for stats in self.by_lesson.values() if stats.is_completed)


class ProgressReader:
    def __init__(self, learning: LearningRepository | None = None, practice: PracticeRepository | None = None):
        self.learning = learning or LearningRepository()
        self.practice = practice or PracticeRepository()

    def collect(self, user_id: str, lesson_ids: list[str]) -> ProgressSnapshot:
        questions = self.practice.list_for_lessons(lesson_ids)
        questions_by_lesson: dict[str, list] = {lesson_id: [] for lesson_id in lesson_ids}
        for question in questions:
            questions_by_lesson.setdefault(question.LessonId, []).append(question)
        question_ids = [question.Id for question in questions]
        attempts = self.practice.list_attempts_for_questions(user_id, question_ids)
        known_questions = set(question_ids)
        progress_rows = {row.LessonId: row for row in self.learning.list_progress(user_id, lesson_ids)}
        objectives: dict[str, str | None] = {}
        for media in self.learning.list_media_for_lessons(lesson_ids):
            objectives.setdefault(media.LessonId, parse_transcript(media.Transcripts)["objective"])

        by_lesson = {}
        for lesson_id in lesson_ids:
            lesson_questions = {question.Id for question in questions_by_lesson.get(lesson_id, [])}
            attempted = {
                attempt.PracticeQuestionId
                for attempt in attempts
                if attempt.PracticeQuestionId in lesson_questions
            }
            progress = progress_rows.get(lesson_id)
            by_lesson[lesson_id] = LessonStats(
                question_count=len(lesson_questions),
                attempted_count=len(attempted),
                is_completed=bool(progress and progress.IsCompleted),
                completed_at=progress.CompletedAt if progress else None,
                objective=objectives.get(lesson_id),
            )
        counted = [attempt for attempt in attempts if attempt.PracticeQuestionId in known_questions]
        return ProgressSnapshot(
            by_lesson=by_lesson,
            correct_attempts=sum(1 for attempt in counted if attempt.IsCorrect),
            total_attempts=len(counted),
        )
