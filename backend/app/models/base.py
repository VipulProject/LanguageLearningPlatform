"""GUID primary keys and the shared audit columns."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import CHAR, TypeDecorator

from app.audit import current_actor_id


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def new_id() -> str:
    return str(uuid.uuid4())


class GUID(TypeDecorator):
    """UUID stored as CHAR(36) on SQLite and as UUID on PostgreSQL."""

    impl = CHAR
    cache_ok = True
    length = 36

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=False))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return str(uuid.UUID(str(value)))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return str(value)


class Base(DeclarativeBase):
    pass


class BaseAuditModel(Base):
    __abstract__ = True

    Id: Mapped[str] = mapped_column(GUID(), primary_key=True, default=new_id)
    Created: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    CreatedBy: Mapped[str | None] = mapped_column(GUID(), nullable=True)
    Updated: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    UpdatedBy: Mapped[str | None] = mapped_column(GUID(), nullable=True)
    Deleted: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    DeletedBy: Mapped[str | None] = mapped_column(GUID(), nullable=True)


def prepare_new(entity: BaseAuditModel) -> BaseAuditModel:
    if not getattr(entity, "Id", None):
        entity.Id = new_id()
    if entity.Created is None:
        entity.Created = utcnow()
    entity.CreatedBy = current_actor_id()
    entity.Updated = None
    entity.UpdatedBy = None
    entity.Deleted = None
    entity.DeletedBy = None
    return entity


def prepare_update(entity: BaseAuditModel) -> BaseAuditModel:
    entity.Updated = utcnow()
    entity.UpdatedBy = current_actor_id()
    return entity
