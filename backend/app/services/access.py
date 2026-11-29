"""Enrollment and level checks shared by learning and practice."""

from app.constants import LEVELS, PREP_LANGUAGE_CODE
from app.errors import AppError
from app.repositories.learning import LearningRepository
from app.services.level_gate import visible_levels


def _repo() -> LearningRepository:
    return LearningRepository()


def require_language(language_id: str):
    language = _repo().get_language(language_id)
    if language is None:
        raise AppError("Language not found.", status=404, code="not_found")
    return language


def require_course_language(language_id: str):
    language = require_language(language_id)
    if language.Code == PREP_LANGUAGE_CODE:
        raise AppError("Language not found.", status=404, code="not_found")
    return language


def passed_level_set(user_id: str, language_id: str) -> set[str]:
    return _repo().passed_levels(user_id, language_id)


def require_enrolled(user_id: str, language_id: str):
    enrollment = _repo().get_enrollment(user_id, language_id)
    if enrollment is None:
        raise AppError("Enroll in this language to start learning.", status=403, code="not_enrolled")
    return enrollment


def require_course(user_id: str, course_id: str):
    course = _repo().get_course(course_id)
    if course is None or _repo().get_enrollment(user_id, course.LanguageId) is None:
        raise AppError("Course not found.", status=404, code="not_found")
    allowed = visible_levels(passed_level_set(user_id, course.LanguageId))
    if course.Level not in allowed:
        raise AppError("Course not found.", status=404, code="not_found")
    return course


def require_lesson(user_id: str, lesson_id: str):
    repo = _repo()
    lesson = repo.get_lesson(lesson_id)
    if lesson is None:
        raise AppError("Lesson not found.", status=404, code="not_found")
    chapter = repo.get_chapter(lesson.ChapterId)
    if chapter is None:
        raise AppError("Lesson not found.", status=404, code="not_found")
    course = require_course(user_id, chapter.CourseId)
    return lesson, chapter, course


def require_open_level(user_id: str, language_id: str, level: str) -> None:
    if level not in LEVELS:
        raise AppError("Level not found.", status=404, code="not_found")
    require_course_language(language_id)
    require_enrolled(user_id, language_id)
    if level not in visible_levels(passed_level_set(user_id, language_id)):
        raise AppError("This level is still locked.", status=403, code="level_locked")
