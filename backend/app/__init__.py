"""JSON API adapter."""

import json
import logging
import mimetypes

from flask import Flask, jsonify, make_response, request
from flask_cors import CORS
from flask_restful import Api
from werkzeug.exceptions import HTTPException

from app.config import STATIC_DIR, Settings, load_settings
from app.db import ensure_runtime_indexes, get_engine, init_engine, remove_session
from app.errors import AppError, error_body
from app.routes import register_routes


def _output_json(data, code, headers=None):
    response = make_response(json.dumps(data, ensure_ascii=False, indent=2), code)
    if headers:
        response.headers.extend(headers)
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    return response


class RestApi(Api):
    def __init__(self, app: Flask):
        super().__init__(app, catch_all_404s=True)
        self.representations["application/json"] = _output_json

    def handle_error(self, error):
        if isinstance(error, AppError):
            return _output_json(error_body(error), error.status)
        if isinstance(error, HTTPException):
            code = error.code or 500
            if code == 404:
                message, name = "That resource does not exist.", "not_found"
            elif code == 405:
                message, name = "That action is not available.", "method_not_allowed"
            elif code == 413:
                message, name = "That request is too large.", "payload_too_large"
            else:
                message, name = "The request could not be completed.", "http_error"
            return _output_json({"error": {"code": name, "message": message}}, code)
        from sqlalchemy.exc import OperationalError

        if isinstance(error, OperationalError) and (
            "locked" in str(error).lower() or "busy" in str(error).lower()
        ):
            return _output_json(
                {"error": {"code": "busy", "message": "The studio is busy with another save. Try again in a moment."}},
                503,
            )
        logging.getLogger("lumen").exception("Unhandled API error")
        return _output_json(
            {"error": {"code": "server_error", "message": "The server could not complete that request."}},
            500,
        )


def create_app(settings: Settings | None = None) -> Flask:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    mimetypes.add_type("audio/wav", ".wav")
    mimetypes.add_type("video/mp4", ".mp4")
    mimetypes.add_type("text/vtt", ".vtt")
    settings = settings or load_settings()
    # Named flask_app because `import app.models` binds the local name `app`.
    flask_app = Flask("lumen", static_folder=str(STATIC_DIR), static_url_path="/static")
    flask_app.config["SETTINGS"] = settings
    flask_app.config["SECRET_KEY"] = settings.secret_key
    flask_app.config["JWT_SECRET_KEY"] = settings.jwt_secret_key
    flask_app.config["DATABASE_URL"] = settings.database_url
    flask_app.config["DEBUG"] = settings.debug
    flask_app.config["PROPAGATE_EXCEPTIONS"] = False
    flask_app.config["MAX_CONTENT_LENGTH"] = 256 * 1024
    flask_app.json.ensure_ascii = False

    init_engine(settings.database_url)
    import app.models  # noqa: F401
    from app.models.base import Base

    Base.metadata.create_all(get_engine())
    ensure_runtime_indexes()

    CORS(
        flask_app,
        resources={r"/api/*": {"origins": list(settings.cors_origins)}, r"/static/*": {"origins": list(settings.cors_origins)}},
    )
    register_routes(RestApi(flask_app))

    @flask_app.get("/")
    def root():
        return jsonify({"service": "lumen-api", "health": "/api/health"})

    @flask_app.before_request
    def log_request():
        flask_app.logger.info("%s %s", request.method, request.path)

    @flask_app.after_request
    def secure_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @flask_app.teardown_appcontext
    def teardown(_exc):
        remove_session()

    @flask_app.errorhandler(AppError)
    def handle_app_error(error: AppError):
        return jsonify(error_body(error)), error.status

    return flask_app
