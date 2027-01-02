from app.audit import current_actor_id
from app.db import Session
from app.models.base import prepare_new, prepare_update, utcnow


class BaseRepository:
    @property
    def session(self):
        return Session()

    def add(self, entity):
        prepare_new(entity)
        self.session.add(entity)
        self.session.flush()
        return entity

    def touch(self, entity):
        prepare_update(entity)
        self.session.flush()
        return entity

    def soft_delete(self, entity):
        entity.Deleted = utcnow()
        entity.DeletedBy = current_actor_id()
        self.session.flush()
        return entity
