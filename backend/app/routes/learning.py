from flask_restful import Resource

from app.security import authenticated
from app.services.learning_service import LearningService
from app.validation import parse_id


class LanguageListResource(Resource):
    def get(self):
        with authenticated() as user:
            return LearningService().list_languages(user.Id)


class LanguageLevelResource(Resource):
    def get(self, language_id):
        with authenticated() as user:
            return LearningService().level_overview(user.Id, parse_id(language_id, "language"))


class EnrollResource(Resource):
    def post(self, language_id):
        with authenticated() as user:
            body, status = LearningService().enroll(user.Id, parse_id(language_id, "language"))
            return body, status


class LevelCourseResource(Resource):
    def get(self, language_id, level):
        with authenticated() as user:
            return LearningService().list_level_courses(user.Id, parse_id(language_id, "language"), level)


class CourseResource(Resource):
    def get(self, course_id):
        with authenticated() as user:
            return LearningService().get_course(user.Id, parse_id(course_id, "course"))


class CourseProgressResource(Resource):
    def get(self, course_id):
        with authenticated() as user:
            return LearningService().course_progress(user.Id, parse_id(course_id, "course"))


class LessonResource(Resource):
    def get(self, lesson_id):
        with authenticated() as user:
            return LearningService().get_lesson(user.Id, parse_id(lesson_id, "lesson"))


class DashboardResource(Resource):
    def get(self):
        with authenticated() as user:
            return LearningService().dashboard(user.Id)
