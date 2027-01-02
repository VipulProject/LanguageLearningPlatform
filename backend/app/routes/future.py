from flask_restful import Resource

from app.security import authenticated
from app.services.future_service import FutureScopeService


class TutorStatusResource(Resource):
    def get(self):
        with authenticated():
            return FutureScopeService().tutor_status()

    def post(self):
        with authenticated():
            FutureScopeService().refuse("tutor")


class McpStatusResource(Resource):
    def get(self):
        with authenticated():
            return FutureScopeService().mcp_status()

    def post(self):
        with authenticated():
            FutureScopeService().refuse("mcp")
