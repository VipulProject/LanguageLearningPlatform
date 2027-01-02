"""Assessment tables. Present for the schema contract. No Phase 1 routes write them."""

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import GUID, BaseAuditModel


class Assessment(BaseAuditModel):
    __tablename__ = "Assessments"
    __table_args__ = (Index("ix_assessments_user_course", "UserId", "CourseId"),)

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    CourseId: Mapped[str] = mapped_column(GUID(), ForeignKey("Courses.Id", ondelete="RESTRICT"), nullable=False)
    Status: Mapped[str] = mapped_column(String(32), nullable=False)


class AssessmentQuestion(BaseAuditModel):
    __tablename__ = "AssessmentQuestions"

    AssessmentId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("Assessments.Id", ondelete="RESTRICT"), nullable=False
    )
    SkillDimension: Mapped[str] = mapped_column(String(32), nullable=False)
    QuestionType: Mapped[str] = mapped_column(String(32), nullable=False)
    QuestionText: Mapped[str] = mapped_column(Text, nullable=False)
    Options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    ExpectedAnswerRubric: Mapped[str | None] = mapped_column(Text, nullable=True)
    Difficulty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    GenerationMetadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class AssessmentResponse(BaseAuditModel):
    __tablename__ = "AssessmentResponses"
    __table_args__ = (
        UniqueConstraint("AssessmentId", "AssessmentQuestionId", name="uq_assessment_responses_question"),
    )

    AssessmentId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("Assessments.Id", ondelete="RESTRICT"), nullable=False
    )
    AssessmentQuestionId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("AssessmentQuestions.Id", ondelete="RESTRICT"), nullable=False
    )
    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    SubmittedAnswer: Mapped[str] = mapped_column(Text, nullable=False)
    Score: Mapped[float | None] = mapped_column(Float, nullable=True)
    EvaluationNotes: Mapped[str | None] = mapped_column(Text, nullable=True)


class AssessmentResult(BaseAuditModel):
    __tablename__ = "AssessmentResults"
    __table_args__ = (UniqueConstraint("AssessmentId", name="uq_assessment_results_assessment"),)

    AssessmentId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("Assessments.Id", ondelete="RESTRICT"), nullable=False
    )
    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    OverallRating: Mapped[int] = mapped_column(Integer, nullable=False)
    ReadingRating: Mapped[int] = mapped_column(Integer, nullable=False)
    WritingRating: Mapped[int] = mapped_column(Integer, nullable=False)
    SpeakingRating: Mapped[int] = mapped_column(Integer, nullable=False)
    PassedForNextLevel: Mapped[bool] = mapped_column(Boolean, nullable=False)
