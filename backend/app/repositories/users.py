from collections import defaultdict

from sqlalchemy import select

from app.models.identity import Role, User, UserRole
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    def by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.Email == email, User.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def get_active(self, user_id: str) -> User | None:
        stmt = select(User).where(User.Id == user_id, User.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def role_names(self, user_id: str) -> list[str]:
        stmt = (
            select(Role.Name)
            .join(UserRole, UserRole.RoleId == Role.Id)
            .where(
                UserRole.UserId == user_id,
                UserRole.Deleted.is_(None),
                Role.Deleted.is_(None),
            )
            .order_by(Role.Name)
        )
        return list(self.session.scalars(stmt).all())

    def role_by_name(self, name: str) -> Role | None:
        stmt = select(Role).where(Role.Name == name, Role.Deleted.is_(None))
        return self.session.scalars(stmt).first()

    def list_users(self) -> list[tuple[User, list[str]]]:
        users = list(self.session.scalars(select(User).where(User.Deleted.is_(None)).order_by(User.Email)).all())
        stmt = (
            select(UserRole.UserId, Role.Name)
            .join(Role, UserRole.RoleId == Role.Id)
            .where(UserRole.Deleted.is_(None), Role.Deleted.is_(None))
        )
        role_map: dict[str, list[str]] = defaultdict(list)
        for user_id, name in self.session.execute(stmt):
            role_map[user_id].append(name)
        return [(user, sorted(role_map.get(user.Id, []))) for user in users]
