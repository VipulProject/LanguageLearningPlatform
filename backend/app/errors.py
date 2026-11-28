"""User-facing application errors. Routes turn these into JSON."""


class AppError(Exception):
    def __init__(self, message: str, *, status: int = 400, code: str = "bad_request", fields: dict | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
        self.fields = fields or None


def error_body(error: AppError) -> dict:
    body = {"error": {"code": error.code, "message": error.message}}
    if error.fields:
        body["error"]["fields"] = error.fields
    return body
