from flask import request
from flask_restful import Resource

from app.security import authenticated
from app.services.assessment_service import AssessmentService
from app.validation import json_object, parse_id


class AssessmentListResource(Resource):
    def get(self):
        with authenticated() as user:
            return AssessmentService().list_for_user(user.Id)


class CourseAssessmentResource(Resource):
    def get(self, course_id):
        with authenticated() as user:
            return AssessmentService().get_overview(user.Id, parse_id(course_id, "course"))

    def post(self, course_id):
        with authenticated() as user:
            body, status = AssessmentService().start(user.Id, parse_id(course_id, "course"))
            return body, status


class AssessmentResponseResource(Resource):
    def post(self, course_id):
        with authenticated() as user:
            return AssessmentService().submit(
                user.Id,
                parse_id(course_id, "course"),
                json_object(request.get_json(silent=True)),
            )


class AssessmentResultResource(Resource):
    def get(self, course_id):
        with authenticated() as user:
            return AssessmentService().get_result(user.Id, parse_id(course_id, "course"))


class AssessmentHistoryResource(Resource):
    def get(self, course_id):
        with authenticated() as user:
            return AssessmentService().list_history(user.Id, parse_id(course_id, "course"))
