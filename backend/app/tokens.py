"""Issue and read JWTs. The token carries only the user id."""

from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app

_ISSUER = "lumen-local"
_HOURS = 8


def issue_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "iss": _ISSUER, "iat": now, "exp": now + timedelta(hours=_HOURS)}
    token = jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")
    return token if isinstance(token, str) else token.decode("utf-8")


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=["HS256"],
        issuer=_ISSUER,
        options={"require": ["exp", "sub", "iss"]},
    )
