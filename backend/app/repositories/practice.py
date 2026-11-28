from sqlalchemy import func, select

from app.models.learning import PracticeAttempt, PracticeQuestion
from app.repositories.base import BaseRepository


class PracticeRepository(BaseRepository):
    def list_for_lessons(self, lesson_ids: list[str]) -> list[PracticeQuestion]:
        if not lesson_ids:
            return []
        stmt = (
            select(PracticeQuestion)
            .where(PracticeQuestion.LessonId.in_(lesson_ids), PracticeQuestion.Deleted.is_(None))
            .order_by(PracticeQuestion.Created, PracticeQuestion.Id)
        )
        return list(self.session.scalars(stmt).all())

    def get_question(self, question_id: str) -> PracticeQuestion | None:
        stmt = select(PracticeQuestion).where(
            PracticeQuestion.Id == question_id,
            PracticeQuestion.Deleted.is_(None),
        )
        return self.session.scalars(stmt).first()

    def list_attempts_for_questions(self, user_id: str, question_ids: list[str]) -> list[PracticeAttempt]:
        if not question_ids:
            return []
        stmt = (
            select(PracticeAttempt)
            .where(
                PracticeAttempt.UserId == user_id,
                PracticeAttempt.PracticeQuestionId.in_(question_ids),
                PracticeAttempt.Deleted.is_(None),
            )
            .order_by(PracticeAttempt.AttemptDate.desc(), PracticeAttempt.Id.desc())
        )
        return list(self.session.scalars(stmt).all())

    def count_attempts(self, user_id: str, question_id: str) -> int:
        stmt = (
            select(func.count())
            .select_from(PracticeAttempt)
            .where(
                PracticeAttempt.UserId == user_id,
                PracticeAttempt.PracticeQuestionId == question_id,
                PracticeAttempt.Deleted.is_(None),
            )
        )
        return int(self.session.scalar(stmt) or 0)
