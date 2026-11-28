"""Database session and short transactions."""

from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import scoped_session, sessionmaker

from app.errors import AppError

Session = scoped_session(sessionmaker(autoflush=True, autocommit=False, expire_on_commit=False))
_engine = None


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    module = type(dbapi_connection).__module__
    if not module.startswith("sqlite3"):
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_engine(database_url: str):
    global _engine
    Session.remove()
    if _engine is not None:
        _engine.dispose()
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    _engine = create_engine(database_url, connect_args=connect_args)
    Session.configure(bind=_engine)
    return _engine


def get_engine():
    if _engine is None:
        raise RuntimeError("Database is not initialized")
    return _engine


@contextmanager
def transaction():
    try:
        yield Session()
        Session.commit()
    except IntegrityError:
        Session.rollback()
        raise AppError("That record already exists.", status=409, code="conflict") from None
    except Exception:
        Session.rollback()
        raise


def remove_session():
    Session.remove()
