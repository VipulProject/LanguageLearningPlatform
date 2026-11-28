"""RAG tables. Present for the schema contract. No Phase 1 routes use them."""

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import GUID, BaseAuditModel


class RAGDocument(BaseAuditModel):
    __tablename__ = "RAGDocuments"

    UploaderId: Mapped[str] = mapped_column(GUID(), ForeignKey("Users.Id", ondelete="RESTRICT"), nullable=False)
    LanguageId: Mapped[str] = mapped_column(GUID(), ForeignKey("Languages.Id", ondelete="RESTRICT"), nullable=False)
    Title: Mapped[str] = mapped_column(String(200), nullable=False)
    SourceTitle: Mapped[str] = mapped_column(String(200), nullable=False)
    Version: Mapped[int] = mapped_column(Integer, nullable=False)
    ExamType: Mapped[str] = mapped_column(String(32), nullable=False)
    ApprovalStatus: Mapped[str] = mapped_column(String(32), nullable=False)


class RAGDocumentChunk(BaseAuditModel):
    __tablename__ = "RAGDocumentChunks"

    DocumentId: Mapped[str] = mapped_column(
        GUID(), ForeignKey("RAGDocuments.Id", ondelete="RESTRICT"), nullable=False
    )
    ChunkText: Mapped[str] = mapped_column(Text, nullable=False)
    ChromaVectorId: Mapped[str | None] = mapped_column(String(128), nullable=True)
