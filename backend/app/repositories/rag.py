from sqlalchemy import select

from app.constants import RAG_APPROVED
from app.models.rag import RAGDocument, RAGDocumentChunk
from app.repositories.base import BaseRepository


class RagRepository(BaseRepository):
    def list_documents(self, language_id: str | None = None, exam_type: str | None = None) -> list[RAGDocument]:
        stmt = select(RAGDocument).where(RAGDocument.Deleted.is_(None))
        if language_id:
            stmt = stmt.where(RAGDocument.LanguageId == language_id)
        if exam_type:
            stmt = stmt.where(RAGDocument.ExamType == exam_type)
        stmt = stmt.order_by(RAGDocument.Created.desc(), RAGDocument.Id.desc())
        return list(self.session.scalars(stmt).all())

    def list_chunks(self, document_ids: list[str]) -> list[RAGDocumentChunk]:
        if not document_ids:
            return []
        stmt = (
            select(RAGDocumentChunk)
            .where(RAGDocumentChunk.DocumentId.in_(document_ids), RAGDocumentChunk.Deleted.is_(None))
            .order_by(RAGDocumentChunk.Created, RAGDocumentChunk.Id)
        )
        return list(self.session.scalars(stmt).all())

    def count_chunks(self, document_id: str) -> int:
        return len(self.list_chunks([document_id]))

    def list_approved_chunks(self) -> list[RAGDocumentChunk]:
        documents = [
            document.Id
            for document in self.list_documents()
            if document.ApprovalStatus == RAG_APPROVED
        ]
        return self.list_chunks(documents)
