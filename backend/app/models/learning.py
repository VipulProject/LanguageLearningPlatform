from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import GUID, BaseAuditModel


class Language(BaseAuditModel):
    __tablename__ = "Languages"

    Code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    Name: Mapped[str] = mapped_column(String(80), nullable=False)


class UserLanguage(BaseAuditModel):
    __tablename__ = "UserLanguages"
    __table_args__ = (UniqueConstraint("UserId", "LanguageId", name="uq_user_languages_user_language"),)

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    LanguageId: Mapped[str] = mapped_column(GUID(), ForeignKey("Languages.Id", ondelete="RESTRICT"), nullable=False)
    EnrolledDate: Mapped[object] = mapped_column(DateTime, nullable=False)


class Course(BaseAuditModel):
    __tablename__ = "Courses"
    __table_args__ = (
        CheckConstraint("Level IN ('Novice', 'Intermediate', 'Expert')", name="ck_courses_level"),
        Index("ix_courses_language", "LanguageId"),
    )

    LanguageId: Mapped[str] = mapped_column(GUID(), ForeignKey("Languages.Id", ondelete="RESTRICT"), nullable=False)
    Title: Mapped[str] = mapped_column(String(200), nullable=False)
    Level: Mapped[str] = mapped_column(String(32), nullable=False)


class Chapter(BaseAuditModel):
    __tablename__ = "Chapters"
    __table_args__ = (Index("ix_chapters_course", "CourseId"),)

    CourseId: Mapped[str] = mapped_column(GUID(), ForeignKey("Courses.Id", ondelete="RESTRICT"), nullable=False)
    Title: Mapped[str] = mapped_column(String(200), nullable=False)


class Lesson(BaseAuditModel):
    __tablename__ = "Lessons"
    __table_args__ = (Index("ix_lessons_chapter", "ChapterId"),)

    ChapterId: Mapped[str] = mapped_column(GUID(), ForeignKey("Chapters.Id", ondelete="RESTRICT"), nullable=False)
    Title: Mapped[str] = mapped_column(String(200), nullable=False)
    SequenceOrder: Mapped[int] = mapped_column(Integer, nullable=False)


class LessonMedia(BaseAuditModel):
    __tablename__ = "LessonMedia"
    __table_args__ = (Index("ix_lesson_media_lesson", "LessonId"),)

    LessonId: Mapped[str] = mapped_column(GUID(), ForeignKey("Lessons.Id", ondelete="RESTRICT"), nullable=False)
    Title: Mapped[str] = mapped_column(String(200), nullable=False)
    MediaType: Mapped[str] = mapped_column(String(16), nullable=False)
    MediaUrl: Mapped[str] = mapped_column(String(500), nullable=False)
    DurationSeconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    Transcripts: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class PracticeQuestion(BaseAuditModel):
    __tablename__ = "PracticeQuestions"
    __table_args__ = (Index("ix_practice_questions_lesson_difficulty", "LessonId", "DifficultyIndex"),)

    LessonId: Mapped[str] = mapped_column(GUID(), ForeignKey("Lessons.Id", ondelete="RESTRICT"), nullable=False)
    QuestionType: Mapped[str] = mapped_column(String(32), nullable=False)
    QuestionText: Mapped[str] = mapped_column(Text, nullable=False)
    Options: Mapped[list | None] = mapped_column(JSON, nullable=True)
    ExpectedAnswer: Mapped[str] = mapped_column(Text, nullable=False)
    DifficultyIndex: Mapped[int] = mapped_column(Integer, nullable=False)
    MediaUrl: Mapped[str | None] = mapped_column(String(500), nullable=True)
    MediaStartOffset: Mapped[float | None] = mapped_column(Float, nullable=True)
    MediaEndOffset: Mapped[float | None] = mapped_column(Float, nullable=True)
    SubtitlesUrl: Mapped[str | None] = mapped_column(String(500), nullable=True)


class PracticeAttempt(BaseAuditModel):
    __tablename__ = "PracticeAttempts"
    __table_args__ = (Index("ix_practice_attempts_user_question", "UserId", "PracticeQuestionId"),)

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    PracticeQuestionId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("PracticeQuestions.Id", ondelete="RESTRICT"), nullable=False
    )
    SubmittedAnswer: Mapped[str] = mapped_column(Text, nullable=False)
    IsCorrect: Mapped[bool] = mapped_column(Boolean, nullable=False)
    AttemptDate: Mapped[object] = mapped_column(DateTime, nullable=False)


class LearningProgress(BaseAuditModel):
    __tablename__ = "LearningProgress"
    __table_args__ = (UniqueConstraint("UserId", "LessonId", name="uq_learning_progress_user_lesson"),)

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    LessonId: Mapped[str] = mapped_column(GUID(), ForeignKey("Lessons.Id", ondelete="RESTRICT"), nullable=False)
    IsCompleted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    CompletedAt: Mapped[object | None] = mapped_column(DateTime, nullable=True)
