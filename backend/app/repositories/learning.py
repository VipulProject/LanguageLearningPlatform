from sqlalchemy import select

from app.models.assessment import Assessment, AssessmentResult
from app.models.learning import (
    Chapter,
    Course,
    Language,
    LearningProgress,
    Lesson,
    LessonMedia,
    UserLanguage,
)
from app.repositories.base import BaseRepository


class LearningRepository(BaseRepository):
    def list_languages(self) -> list[Language]:
        stmt = select(Language).where(Language.Deleted.is_(None)).order_by(Language.Name)
        return list(self.session.scalars(stmt).all())

    def get_language(self, language_id: str) -> Language | None:
        stmt = select(Language).where(Language.Id == language_id, Language.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def get_language_by_code(self, code: str) -> Language | None:
        stmt = select(Language).where(Language.Code == code, Language.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def get_enrollment(self, user_id: str, language_id: str) -> UserLanguage | None:
        stmt = select(UserLanguage).where(
            UserLanguage.UserId == user_id,
            UserLanguage.LanguageId == language_id,
            UserLanguage.Deleted.is_(None),
        )
        return self.session.scalars(stmt).first()

    def list_enrollments(self, user_id: str):
        stmt = (
            select(UserLanguage, Language)
            .join(Language, UserLanguage.LanguageId == Language.Id)
            .where(
                UserLanguage.UserId == user_id,
                UserLanguage.Deleted.is_(None),
                Language.Deleted.is_(None),
            )
            .order_by(Language.Name)
        )
        return list(self.session.execute(stmt).all())

    def list_courses(self, language_id: str, level: str | None = None) -> list[Course]:
        stmt = select(Course).where(Course.LanguageId == language_id, Course.Deleted.is_(None))
        if level is not None:
            stmt = stmt.where(Course.Level == level)
        stmt = stmt.order_by(Course.Created, Course.Title)
        return list(self.session.scalars(stmt).all())

    def get_course(self, course_id: str) -> Course | None:
        stmt = select(Course).where(Course.Id == course_id, Course.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def list_chapters(self, course_id: str) -> list[Chapter]:
        stmt = (
            select(Chapter)
            .where(Chapter.CourseId == course_id, Chapter.Deleted.is_(None))
            .order_by(Chapter.Created, Chapter.Id)
        )
        return list(self.session.scalars(stmt).all())

    def get_chapter(self, chapter_id: str) -> Chapter | None:
        stmt = select(Chapter).where(Chapter.Id == chapter_id, Chapter.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def list_lessons_for_course(self, course_id: str) -> list[tuple[Lesson, Chapter]]:
        stmt = (
            select(Lesson, Chapter)
            .join(Chapter, Lesson.ChapterId == Chapter.Id)
            .where(
                Chapter.CourseId == course_id,
                Lesson.Deleted.is_(None),
                Chapter.Deleted.is_(None),
            )
            .order_by(Chapter.Created, Lesson.SequenceOrder, Lesson.Id)
        )
        return list(self.session.execute(stmt).all())

    def get_lesson(self, lesson_id: str) -> Lesson | None:
        stmt = select(Lesson).where(Lesson.Id == lesson_id, Lesson.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def get_primary_media(self, lesson_id: str) -> LessonMedia | None:
        stmt = (
            select(LessonMedia)
            .where(LessonMedia.LessonId == lesson_id, LessonMedia.Deleted.is_(None))
            .order_by(LessonMedia.Created, LessonMedia.Id)
        )
        return self.session.scalars(stmt).first()

    def list_media_for_lessons(self, lesson_ids: list[str]) -> list[LessonMedia]:
        if not lesson_ids:
            return []
        stmt = (
            select(LessonMedia)
            .where(LessonMedia.LessonId.in_(lesson_ids), LessonMedia.Deleted.is_(None))
            .order_by(LessonMedia.Created, LessonMedia.Id)
        )
        return list(self.session.scalars(stmt).all())

    def get_progress(self, user_id: str, lesson_id: str) -> LearningProgress | None:
        stmt = select(LearningProgress).where(
            LearningProgress.UserId == user_id,
            LearningProgress.LessonId == lesson_id,
            LearningProgress.Deleted.is_(None),
        )
        return self.session.scalars(stmt).first()

    def list_progress(self, user_id: str, lesson_ids: list[str]) -> list[LearningProgress]:
        if not lesson_ids:
            return []
        stmt = select(LearningProgress).where(
            LearningProgress.UserId == user_id,
            LearningProgress.LessonId.in_(lesson_ids),
            LearningProgress.Deleted.is_(None),
        )
        return list(self.session.scalars(stmt).all())

    def passed_levels(self, user_id: str, language_id: str) -> set[str]:
        stmt = (
            select(Course.Level)
            .join(Assessment, Assessment.CourseId == Course.Id)
            .join(AssessmentResult, AssessmentResult.AssessmentId == Assessment.Id)
            .where(
                Course.LanguageId == language_id,
                Course.Deleted.is_(None),
                Assessment.UserId == user_id,
                Assessment.Deleted.is_(None),
                AssessmentResult.UserId == user_id,
                AssessmentResult.PassedForNextLevel.is_(True),
                AssessmentResult.Deleted.is_(None),
            )
        )
        return set(self.session.scalars(stmt).all())

    def list_admin_courses(self):
        stmt = (
            select(Course, Language)
            .join(Language, Course.LanguageId == Language.Id)
            .where(Course.Deleted.is_(None), Language.Deleted.is_(None))
            .order_by(Language.Name, Course.Created)
        )
        return list(self.session.execute(stmt).all())

    def list_admin_lessons(self):
        stmt = (
            select(Lesson, Chapter, Course)
            .join(Chapter, Lesson.ChapterId == Chapter.Id)
            .join(Course, Chapter.CourseId == Course.Id)
            .where(Lesson.Deleted.is_(None), Chapter.Deleted.is_(None), Course.Deleted.is_(None))
        )
        return list(self.session.execute(stmt).all())
