from flask import request
from flask_restful import Resource

from app.security import authenticated
from app.services.practice_service import PracticeService
from app.validation import json_object, parse_id


class LessonQuestionResource(Resource):
    def get(self, lesson_id):
        with authenticated() as user:
            return PracticeService().list_questions(user.Id, parse_id(lesson_id, "lesson"))


class AttemptResource(Resource):
    def post(self):
        with authenticated() as user:
            body, status = PracticeService().submit_attempt(user.Id, json_object(request.get_json(silent=True)))
            return body, status


class CompleteLessonResource(Resource):
    def post(self, lesson_id):
        with authenticated() as user:
            return PracticeService().complete_lesson(user.Id, parse_id(lesson_id, "lesson"))
