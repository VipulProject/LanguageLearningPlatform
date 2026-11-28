"""Authenticate the request and remember who should stamp audit columns."""

from contextlib import contextmanager

import jwt
from flask import current_app, g, request

from app.audit import reset_actor, set_actor
from app.constants import ROLE_ADMIN
from app.errors import AppError
from app.repositories.users import UserRepository
from app.tokens import decode_token


def _load_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AppError("Sign in to continue.", status=401, code="unauthorized")
    raw = header[7:].strip()
    try:
        payload = decode_token(raw)
    except jwt.PyJWTError:
        current_app.logger.info("Rejected an invalid session token")
        raise AppError("Your session is no longer valid. Sign in again.", status=401, code="unauthorized")
    user = UserRepository().get_active(str(payload.get("sub") or ""))
    if user is None:
        raise AppError("Your session is no longer valid. Sign in again.", status=401, code="unauthorized")
    roles = UserRepository().role_names(user.Id)
    return user, roles


@contextmanager
def authenticated():
    user, roles = _load_user()
    token = set_actor(user.Id)
    g.user = user
    g.roles = roles
    try:
        yield user
    finally:
        reset_actor(token)


@contextmanager
def admin_only():
    with authenticated() as user:
        if ROLE_ADMIN not in g.roles:
            raise AppError("You do not have access to that.", status=403, code="forbidden")
        yield user
