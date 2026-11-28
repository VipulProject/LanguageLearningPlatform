"""Tutor and conversation tables. Present and inactive in this phase."""

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import GUID, BaseAuditModel


class TutorProfile(BaseAuditModel):
    __tablename__ = "TutorProfiles"

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)


class TutorSession(BaseAuditModel):
    __tablename__ = "TutorSessions"

    TutorId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    StudentId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)


class TutorFeedback(BaseAuditModel):
    __tablename__ = "TutorFeedback"

    SessionId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("TutorSessions.Id", ondelete="RESTRICT"), nullable=False
    )


class Conversation(BaseAuditModel):
    __tablename__ = "Conversations"

    UserId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    Status: Mapped[str] = mapped_column(String(32), nullable=False)


class ConversationMessage(BaseAuditModel):
    __tablename__ = "ConversationMessages"

    ConversationId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("Conversations.Id", ondelete="RESTRICT"), nullable=False
    )
    SenderType: Mapped[str] = mapped_column(String(32), nullable=False)
    MessageText: Mapped[str] = mapped_column(Text, nullable=False)
