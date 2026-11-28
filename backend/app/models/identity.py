from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import GUID, BaseAuditModel


class User(BaseAuditModel):
    __tablename__ = "Users"

    Email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    PasswordHash: Mapped[str] = mapped_column(String(512), nullable=False)
    FirstName: Mapped[str] = mapped_column(String(80), nullable=False)
    LastName: Mapped[str] = mapped_column(String(80), nullable=False)


class Role(BaseAuditModel):
    __tablename__ = "Roles"

    Name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)


class UserRole(BaseAuditModel):
    __tablename__ = "UserRoles"
    __table_args__ = (UniqueConstraint("UserId", "RoleId", name="uq_user_roles_user_role"),)

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    RoleId: Mapped[str] = mapped_column(GUID(), ForeignKey("Roles.Id", ondelete="RESTRICT"), nullable=False)
