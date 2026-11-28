"""Server-side audit actor. Clients cannot supply these fields."""

from contextvars import ContextVar

_actor: ContextVar[str | None] = ContextVar("audit_actor", default=None)


def set_actor(user_id: str | None):
    return _actor.set(user_id)


def reset_actor(token) -> None:
    _actor.reset(token)


def current_actor_id() -> str | None:
    return _actor.get()
