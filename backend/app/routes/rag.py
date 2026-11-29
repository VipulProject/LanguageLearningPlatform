from flask import g, request
from flask_restful import Resource

from app.constants import ROLE_ADMIN
from app.security import admin_only, authenticated
from app.services.rag_service import RagService
from app.validation import json_object


class PrepDocumentResource(Resource):
    def get(self):
        with authenticated() as user:
            return RagService().list_documents(
                user.Id,
                request.args.get("languageId", ""),
                request.args.get("examType", ""),
                ROLE_ADMIN in g.roles,
            )

    def post(self):
        with admin_only() as user:
            body, status = RagService().upload(user.Id, json_object(request.get_json(silent=True)))
            return body, status


class PrepAskResource(Resource):
    def post(self):
        with authenticated() as user:
            return RagService().ask(
                user.Id,
                json_object(request.get_json(silent=True)),
                ROLE_ADMIN in g.roles,
            )
