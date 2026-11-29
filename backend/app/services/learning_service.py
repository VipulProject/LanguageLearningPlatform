"""Catalog, enrollment, dashboards, and progress."""

from app.constants import LEVELS, PREP_LANGUAGE_CODE
from app.db import transaction
from app.models.base import utcnow
from app.models.learning import UserLanguage
from app.repositories.learning import LearningRepository
from app.repositories.practice import PracticeRepository
from app.serialize import iso
from app.services.access import (
    passed_level_set,
    require_course,
    require_course_language,
    require_lesson,
    require_open_level,
)
from app.services.level_gate import current_level, visible_levels
from app.services.progress_reader import ProgressReader
from app.services.transcripts import parse_transcript


def _stats_payload(stats_snapshot, lessons_total: int) -> dict:
    return {
        "lessonsTotal": lessons_total,
        "lessonsCompleted": stats_snapshot.lessons_completed,
        "correctAttempts": stats_snapshot.correct_attempts,
        "totalAttempts": stats_snapshot.total_attempts,
        "practiceAccuracy": stats_snapshot.accuracy,
    }


class LearningService:
    def __init__(self, learning: LearningRepository | None = None, practice: PracticeRepository | None = None):
        self.learning = learning or LearningRepository()
        self.practice = practice or PracticeRepository()

    def _reader(self) -> ProgressReader:
        return ProgressReader(self.learning, self.practice)

    def list_languages(self, user_id: str) -> dict:
        with transaction():
            languages = []
            for language in self.learning.list_languages():
                if language.Code == PREP_LANGUAGE_CODE:
                    continue
                enrollment = self.learning.get_enrollment(user_id, language.Id)
                languages.append(
                    {
                        "id": language.Id,
                        "code": language.Code,
                        "name": language.Name,
                        "enrolled": enrollment is not None,
                    }
                )
        return {"languages": languages}

    def level_overview(self, user_id: str, language_id: str) -> dict:
        with transaction():
            language = require_course_language(language_id)
            enrollment = self.learning.get_enrollment(user_id, language.Id)
            passed = passed_level_set(user_id, language.Id) if enrollment else set()
            unlocked = visible_levels(passed) if enrollment else set()
            courses = self.learning.list_courses(language.Id)
            levels = []
            for level in LEVELS:
                is_open = level in unlocked
                level_courses = [course for course in courses if course.Level == level]
                levels.append(
                    {
                        "name": level,
                        "unlocked": is_open,
                        "lockReason": None if is_open else ("enroll" if enrollment is None else "previous_level"),
                        "courseCount": len(level_courses),
                        "courses": [
                            {"id": course.Id, "title": course.Title} if is_open else {"title": course.Title}
                            for course in level_courses
                        ],
                    }
                )
            return {
                "language": {"id": language.Id, "code": language.Code, "name": language.Name},
                "enrolled": enrollment is not None,
                "currentLevel": current_level(passed) if enrollment else None,
                "levels": levels,
            }

    def enroll(self, user_id: str, language_id: str) -> tuple[dict, int]:
        with transaction():
            language = require_course_language(language_id)
            existing = self.learning.get_enrollment(user_id, language.Id)
            created = False
            if existing is None:
                existing = self.learning.add(
                    UserLanguage(UserId=user_id, LanguageId=language.Id, EnrolledDate=utcnow())
                )
                created = True
            body = {
                "languageId": language.Id,
                "code": language.Code,
                "name": language.Name,
                "enrolledDate": iso(existing.EnrolledDate),
            }
        return body, 201 if created else 200

    def list_level_courses(self, user_id: str, language_id: str, level: str) -> dict:
        with transaction():
            require_open_level(user_id, language_id, level)
            language = self.learning.get_language(language_id)
            courses = []
            for course in self.learning.list_courses(language_id, level):
                courses.append(self._course_card(user_id, course))
            return {
                "language": {"id": language.Id, "code": language.Code, "name": language.Name},
                "level": level,
                "courses": courses,
            }

    def get_course(self, user_id: str, course_id: str) -> dict:
        with transaction():
            course = require_course(user_id, course_id)
            return self._course_detail(user_id, course)

    def course_progress(self, user_id: str, course_id: str) -> dict:
        with transaction():
            course = require_course(user_id, course_id)
            detail = self._course_detail(user_id, course)
            lessons = []
            for chapter in detail["chapters"]:
                for lesson in chapter["lessons"]:
                    lessons.append({**lesson, "chapterTitle": chapter["title"]})
            return {"course": {key: detail[key] for key in detail if key != "chapters"}, "lessons": lessons}

    def get_lesson(self, user_id: str, lesson_id: str) -> dict:
        with transaction():
            lesson, chapter, course = require_lesson(user_id, lesson_id)
            language = self.learning.get_language(course.LanguageId)
            rows = self.learning.list_lessons_for_course(course.Id)
            ordered = [item for item, _chapter in rows]
            index = next((i for i, item in enumerate(ordered) if item.Id == lesson.Id), 0)
            snapshot = self._reader().collect(user_id, [item.Id for item in ordered])
            stats = snapshot.by_lesson[lesson.Id]
            media = self.learning.get_primary_media(lesson.Id)
            transcript = parse_transcript(media.Transcripts if media else None)
            previous_lesson = ordered[index - 1] if index > 0 else None
            next_lesson = ordered[index + 1] if index + 1 < len(ordered) else None
            return {
                "id": lesson.Id,
                "title": lesson.Title,
                "sequenceOrder": lesson.SequenceOrder,
                "objective": stats.objective,
                "isCompleted": stats.is_completed,
                "completedAt": iso(stats.completed_at),
                "readyToComplete": stats.ready and not stats.is_completed,
                "questionCount": stats.question_count,
                "attemptedCount": stats.attempted_count,
                "course": {"id": course.Id, "title": course.Title, "level": course.Level},
                "chapter": {"id": chapter.Id, "title": chapter.Title},
                "language": {"id": language.Id, "code": language.Code, "name": language.Name},
                "media": None
                if media is None
                else {
                    "title": media.Title,
                    "mediaType": media.MediaType,
                    "mediaUrl": media.MediaUrl,
                    "durationSeconds": media.DurationSeconds,
                    "objective": transcript["objective"],
                    "subtitlesUrl": transcript["subtitlesUrl"],
                    "cues": transcript["cues"],
                },
                "previousLesson": None
                if previous_lesson is None
                else {"id": previous_lesson.Id, "title": previous_lesson.Title},
                "nextLesson": None if next_lesson is None else {"id": next_lesson.Id, "title": next_lesson.Title},
            }

    def dashboard(self, user_id: str) -> dict:
        with transaction():
            languages = []
            for enrollment, language in self.learning.list_enrollments(user_id):
                passed = passed_level_set(user_id, language.Id)
                unlocked = visible_levels(passed)
                cards = []
                for course in self.learning.list_courses(language.Id):
                    if course.Level not in unlocked:
                        continue
                    cards.append(self._course_card(user_id, course))
                languages.append(
                    {
                        "id": language.Id,
                        "code": language.Code,
                        "name": language.Name,
                        "enrolledDate": iso(enrollment.EnrolledDate),
                        "currentLevel": current_level(passed),
                        "courses": cards,
                    }
                )
        return {"languages": languages}

    def _course_card(self, user_id: str, course) -> dict:
        detail = self._course_detail(user_id, course)
        return {
            "id": detail["id"],
            "title": detail["title"],
            "level": detail["level"],
            "language": detail["language"],
            "lessonsTotal": detail["lessonsTotal"],
            "lessonsCompleted": detail["lessonsCompleted"],
            "correctAttempts": detail["correctAttempts"],
            "totalAttempts": detail["totalAttempts"],
            "practiceAccuracy": detail["practiceAccuracy"],
            "continueLesson": detail["continueLesson"],
        }

    def _course_detail(self, user_id: str, course) -> dict:
        language = self.learning.get_language(course.LanguageId)
        rows = self.learning.list_lessons_for_course(course.Id)
        lesson_ids = [lesson.Id for lesson, _chapter in rows]
        snapshot = self._reader().collect(user_id, lesson_ids)
        chapters = []
        chapter_index = {}
        for lesson, chapter in rows:
            if chapter.Id not in chapter_index:
                chapter_index[chapter.Id] = {"id": chapter.Id, "title": chapter.Title, "lessons": []}
                chapters.append(chapter_index[chapter.Id])
            stats = snapshot.by_lesson[lesson.Id]
            chapter_index[chapter.Id]["lessons"].append(
                {
                    "id": lesson.Id,
                    "title": lesson.Title,
                    "sequenceOrder": lesson.SequenceOrder,
                    "objective": stats.objective,
                    "isCompleted": stats.is_completed,
                    "questionCount": stats.question_count,
                    "attemptedCount": stats.attempted_count,
                }
            )
        continue_lesson = None
        for lesson, _chapter in rows:
            if not snapshot.by_lesson[lesson.Id].is_completed:
                continue_lesson = {"id": lesson.Id, "title": lesson.Title}
                break
        return {
            "id": course.Id,
            "title": course.Title,
            "level": course.Level,
            "language": {"id": language.Id, "code": language.Code, "name": language.Name},
            "chapters": chapters,
            "continueLesson": continue_lesson,
            **_stats_payload(snapshot, len(lesson_ids)),
        }
