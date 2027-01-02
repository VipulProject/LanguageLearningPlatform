"""Database session and short transactions."""

from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import scoped_session, sessionmaker

from app.errors import AppError

Session = scoped_session(sessionmaker(autoflush=True, autocommit=False, expire_on_commit=False))
_engine = None

BUSY_MESSAGE = "The studio is busy with another save. Try again in a moment."


def _is_sqlite(dbapi_connection) -> bool:
    return type(dbapi_connection).__module__.startswith("sqlite3")


@event.listens_for(Engine, "connect")
def _configure_sqlite(dbapi_connection, _connection_record):
    if not _is_sqlite(dbapi_connection):
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


def init_engine(database_url: str):
    global _engine
    Session.remove()
    if _engine is not None:
        _engine.dispose()
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False, "timeout": 30}
    _engine = create_engine(database_url, connect_args=connect_args)
    Session.configure(bind=_engine)
    return _engine


def get_engine():
    if _engine is None:
        raise RuntimeError("Database is not initialized")
    return _engine


def ensure_runtime_indexes() -> None:
    """Add uniqueness that create_all will not attach to an existing SQLite file."""
    engine = get_engine()
    statements = (
        'CREATE UNIQUE INDEX IF NOT EXISTS uq_assessment_results_assessment ON "AssessmentResults" ("AssessmentId")',
        'CREATE UNIQUE INDEX IF NOT EXISTS uq_assessment_responses_question ON "AssessmentResponses" ("AssessmentId", "AssessmentQuestionId")',
        'CREATE INDEX IF NOT EXISTS ix_learning_progress_user_lesson ON "LearningProgress" ("UserId", "LessonId")',
        'CREATE INDEX IF NOT EXISTS ix_assessments_user_course_status ON "Assessments" ("UserId", "CourseId", "Status")',
    )
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


@contextmanager
def transaction():
    try:
        yield Session()
        Session.commit()
    except IntegrityError:
        Session.rollback()
        raise AppError("That record already exists.", status=409, code="conflict") from None
    except OperationalError as exc:
        Session.rollback()
        message = str(exc).lower()
        if "locked" in message or "busy" in message:
            raise AppError(BUSY_MESSAGE, status=503, code="busy") from None
        raise
    except Exception:
        Session.rollback()
        raise


def remove_session():
    Session.remove()
