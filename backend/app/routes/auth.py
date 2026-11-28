from flask import g, request
from flask_restful import Resource

from app.security import authenticated
from app.services.auth_service import AuthService
from app.validation import json_object


class RegisterResource(Resource):
    def post(self):
        body, status = AuthService().register(json_object(request.get_json(silent=True)))
        return body, status


class LoginResource(Resource):
    def post(self):
        return AuthService().login(json_object(request.get_json(silent=True)))


class MeResource(Resource):
    def get(self):
        with authenticated() as user:
            return AuthService().me(user, list(g.roles))
