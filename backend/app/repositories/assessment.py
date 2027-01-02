from sqlalchemy import select

from app.models.assessment import Assessment, AssessmentQuestion, AssessmentResponse, AssessmentResult
from app.repositories.base import BaseRepository


class AssessmentRepository(BaseRepository):
    def latest_for_course(self, user_id: str, course_id: str) -> Assessment | None:
        stmt = (
            select(Assessment)
            .where(
                Assessment.UserId == user_id,
                Assessment.CourseId == course_id,
                Assessment.Deleted.is_(None),
            )
            .order_by(Assessment.Created.desc(), Assessment.Id.desc())
        )
        return self.session.scalars(stmt).first()

    def list_for_course(self, user_id: str, course_id: str) -> list[Assessment]:
        stmt = (
            select(Assessment)
            .where(
                Assessment.UserId == user_id,
                Assessment.CourseId == course_id,
                Assessment.Deleted.is_(None),
            )
            .order_by(Assessment.Created.desc(), Assessment.Id.desc())
        )
        return list(self.session.scalars(stmt).all())

    def get(self, assessment_id: str) -> Assessment | None:
        stmt = select(Assessment).where(Assessment.Id == assessment_id, Assessment.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def list_questions(self, assessment_id: str) -> list[AssessmentQuestion]:
        stmt = (
            select(AssessmentQuestion)
            .where(AssessmentQuestion.AssessmentId == assessment_id, AssessmentQuestion.Deleted.is_(None))
            .order_by(AssessmentQuestion.Created, AssessmentQuestion.Id)
        )
        return list(self.session.scalars(stmt).all())

    def get_result(self, assessment_id: str) -> AssessmentResult | None:
        stmt = select(AssessmentResult).where(
            AssessmentResult.AssessmentId == assessment_id,
            AssessmentResult.Deleted.is_(None),
        )
        return self.session.scalars(stmt).first()

    def list_responses(self, assessment_id: str) -> list[AssessmentResponse]:
        stmt = select(AssessmentResponse).where(
            AssessmentResponse.AssessmentId == assessment_id,
            AssessmentResponse.Deleted.is_(None),
        )
        return list(self.session.scalars(stmt).all())
