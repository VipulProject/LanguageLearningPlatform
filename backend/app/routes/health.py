from flask_restful import Resource
from sqlalchemy import text

from app.db import Session, transaction


class HealthResource(Resource):
    def get(self):
        with transaction():
            Session().execute(text("SELECT 1"))
        return {"status": "ok"}
