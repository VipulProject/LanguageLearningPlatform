"""Minimal admin lists. There is no editing desk in this phase."""

from app.constants import LEVELS
from app.db import transaction
from app.repositories.learning import LearningRepository
from app.repositories.users import UserRepository


class AdminService:
    def __init__(self, users: UserRepository | None = None, learning: LearningRepository | None = None):
        self.users = users or UserRepository()
        self.learning = learning or LearningRepository()

    def list_users(self) -> dict:
        with transaction():
            rows = [
                {
                    "id": user.Id,
                    "email": user.Email,
                    "firstName": user.FirstName,
                    "lastName": user.LastName,
                    "roles": roles,
                }
                for user, roles in self.users.list_users()
            ]
        return {"users": rows}

    def list_courses(self) -> dict:
        with transaction():
            courses = []
            for course, language in self.learning.list_admin_courses():
                courses.append(
                    {
                        "id": course.Id,
                        "title": course.Title,
                        "level": course.Level,
                        "languageName": language.Name,
                        "languageCode": language.Code,
                    }
                )
            courses.sort(key=lambda item: (item["languageName"], LEVELS.index(item["level"]), item["title"]))
        return {"courses": courses}

    def list_lessons(self) -> dict:
        with transaction():
            lessons = []
            for lesson, chapter, course in self.learning.list_admin_lessons():
                lessons.append(
                    {
                        "id": lesson.Id,
                        "title": lesson.Title,
                        "sequenceOrder": lesson.SequenceOrder,
                        "chapterTitle": chapter.Title,
                        "courseTitle": course.Title,
                        "level": course.Level,
                    }
                )
            lessons.sort(key=lambda item: (item["courseTitle"], item["chapterTitle"], item["sequenceOrder"], item["title"]))
        return {"lessons": lessons}
