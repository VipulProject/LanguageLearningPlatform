from flask_restful import Resource

from app.security import admin_only
from app.services.admin_service import AdminService


class AdminUserResource(Resource):
    def get(self):
        with admin_only():
            return AdminService().list_users()


class AdminCourseResource(Resource):
    def get(self):
        with admin_only():
            return AdminService().list_courses()


class AdminLessonResource(Resource):
    def get(self):
        with admin_only():
            return AdminService().list_lessons()
