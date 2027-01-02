"""IELTS and TOEFL prep. Separate from course practice and from the final assessment."""

from __future__ import annotations

import json
import re

from app.ai.chunking import chunk_text
from app.ai.contracts import validate_rag_answer
from app.ai.json_call import call_json
from app.ai.vector_store import LocalVectorStore
from app.config import INSTANCE_DIR, current_settings
from app.locks import named_lock
from app.constants import EXAM_TYPES, PREP_LANGUAGE_CODE, PREP_LANGUAGE_NAME, RAG_APPROVED, RAG_SUPERSEDED
from app.db import transaction
from app.errors import AppError
from app.models.learning import Language
from app.models.rag import RAGDocument, RAGDocumentChunk
from app.repositories.learning import LearningRepository
from app.repositories.rag import RagRepository
from app.services.learner_context import clip
from app.validation import validation_error

_RAG_SYSTEM = (
    "Answer only from the supplied chunks. Return JSON with answer (string) and "
    "citationIds (array of chunk ids you used, at most 3). If the chunks do not contain "
    "the answer, say so and return an empty citationIds array."
)


def _exam(value) -> str:
    if not isinstance(value, str):
        return ""
    token = value.strip().upper()
    if token in EXAM_TYPES:
        return token
    return ""


def _lexical_rank(chunks: list[RAGDocumentChunk], question: str, limit: int = 3) -> list[RAGDocumentChunk]:
    tokens = set(re.findall(r"[a-z0-9]+", question.lower()))
    scored = []
    for chunk in chunks:
        words = set(re.findall(r"[a-z0-9]+", chunk.ChunkText.lower()))
        scored.append((len(tokens & words), chunk))
    scored.sort(key=lambda item: (-item[0], item[1].Created, item[1].Id))
    picked = [chunk for score, chunk in scored if score > 0][:limit]
    if picked:
        return picked
    return [chunk for _score, chunk in scored[:limit]]


def _require_prep_student(user_id: str, is_admin: bool) -> None:
    if is_admin:
        return
    if not LearningRepository().list_enrollments(user_id):
        raise AppError("Enroll in a course before you use exam prep.", status=403, code="not_enrolled")


class RagService:
    def __init__(self, repository=None, llm=None, embeddings=None, vectors=None):
        self.repository = repository or RagRepository()
        self.llm = llm
        self.embeddings = embeddings
        self.vectors = vectors or LocalVectorStore(INSTANCE_DIR / "vector_index.json")

    def _llm(self):
        if self.llm is None:
            from app.ai.factory import build_llm

            self.llm = build_llm()
        return self.llm

    def _embeddings(self):
        if self.embeddings is None:
            from app.ai.factory import build_embeddings

            self.embeddings = build_embeddings()
        return self.embeddings

    def _english_library(self) -> Language:
        learning = LearningRepository()
        language = learning.get_language_by_code(PREP_LANGUAGE_CODE)
        if language is None:
            language = learning.add(Language(Code=PREP_LANGUAGE_CODE, Name=PREP_LANGUAGE_NAME))
        for exam in EXAM_TYPES:
            grouped: dict[str, list[RAGDocument]] = {}
            for document in self.repository.list_documents(exam_type=exam):
                grouped.setdefault(document.SourceTitle.casefold(), []).append(document)
            for group in grouped.values():
                ordered = sorted(group, key=lambda item: (item.Created, item.Id))
                latest = ordered[-1]
                for index, document in enumerate(ordered, start=1):
                    status = RAG_APPROVED if document is latest else RAG_SUPERSEDED
                    if (
                        document.LanguageId != language.Id
                        or document.Version != index
                        or document.ApprovalStatus != status
                    ):
                        document.LanguageId = language.Id
                        document.Version = index
                        document.ApprovalStatus = status
                        self.repository.touch(document)
        return language

    def list_documents(self, user_id: str, exam_type: str, is_admin: bool) -> dict:
        exam = _exam(exam_type)
        if not exam:
            raise validation_error({"examType": "Choose IELTS or TOEFL."})
        with transaction():
            language = self._english_library()
            _require_prep_student(user_id, is_admin)
            documents = [
                document
                for document in self.repository.list_documents(language.Id, exam)
                if document.ApprovalStatus == RAG_APPROVED
            ]
        self.sync_vectors()
        with transaction():
            language = self._english_library()
            documents = [
                document
                for document in self.repository.list_documents(language.Id, exam)
                if document.ApprovalStatus == RAG_APPROVED
            ]
            return {
                "documents": [
                    self._document_body(document, self.repository.count_chunks(document.Id))
                    for document in documents
                ]
            }

    def upload(self, user_id: str, payload: dict) -> tuple[dict, int]:
        title = payload.get("title")
        source = payload.get("sourceTitle")
        text = payload.get("text")
        exam = _exam(payload.get("examType"))
        fields = {}
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
            fields["title"] = "Enter a title of 1 to 200 characters."
        if not isinstance(source, str) or not 1 <= len(source.strip()) <= 200:
            fields["sourceTitle"] = "Enter a source title of 1 to 200 characters."
        if not exam:
            fields["examType"] = "Choose IELTS or TOEFL."
        if not isinstance(text, str) or not 80 <= len(text.strip()) <= 12000:
            fields["text"] = "Paste 80 to 12,000 characters of prep material."
        if fields:
            raise validation_error(fields)
        title = " ".join(title.split())
        source = " ".join(source.split())
        text = text.strip()
        parts = chunk_text(text)
        if not parts:
            raise validation_error({"text": "That text could not be split into prep sections."})
        embedder = self._embeddings()
        vectors = embedder.embed(parts)
        if len(vectors) != len(parts):
            raise AppError("The embedding request did not complete. Try again.", status=502, code="model_output")
        retired_ids: list[str] = []
        with named_lock(f"rag-upload:{exam}:{source.casefold()}"):
            with transaction():
                language = self._english_library()
                version = 1
                for existing in self.repository.list_documents(language.Id, exam):
                    if existing.SourceTitle.casefold() != source.casefold():
                        continue
                    version = max(version, existing.Version + 1)
                    if existing.ApprovalStatus == RAG_APPROVED:
                        existing.ApprovalStatus = RAG_SUPERSEDED
                        self.repository.touch(existing)
                        retired_ids.extend(
                            chunk.ChromaVectorId or chunk.Id
                            for chunk in self.repository.list_chunks([existing.Id])
                        )
                document = self.repository.add(
                    RAGDocument(
                        UploaderId=user_id,
                        LanguageId=language.Id,
                        Title=title,
                        SourceTitle=source,
                        Version=version,
                        ExamType=exam,
                        ApprovalStatus=RAG_APPROVED,
                    )
                )
                stored = []
                for index, (part, vector) in enumerate(zip(parts, vectors)):
                    chunk = self.repository.add(
                        RAGDocumentChunk(DocumentId=document.Id, ChunkText=part, ChromaVectorId=None)
                    )
                    chunk.ChromaVectorId = chunk.Id
                    self.repository.touch(chunk)
                    stored.append((chunk.Id, vector, index))
                body = self._document_body(document, len(stored))
            self.vectors.upsert([(vector_id, vector) for vector_id, vector, _index in stored], embedder.model_name)
            self.vectors.delete(retired_ids)
            self.sync_vectors()
        return {"document": body}, 201

    def sync_vectors(self) -> dict:
        """Keep the vector file aligned with approved chunks and drop superseded ids."""
        embedder = self._embeddings()
        with transaction():
            approved = [
                chunk
                for chunk in self.repository.list_approved_chunks()
                if (chunk.ChunkText or "").strip()
            ]
            wanted = [(chunk.ChromaVectorId or chunk.Id, chunk.ChunkText) for chunk in approved]
        allowed = {vector_id for vector_id, _text in wanted}
        removed = self.vectors.keep_only(allowed)
        missing_ids = self.vectors.missing([vector_id for vector_id, _text in wanted], embedder.model_name)
        rebuilt = 0
        if missing_ids:
            by_id = {vector_id: text for vector_id, text in wanted}
            texts = [by_id[vector_id] for vector_id in missing_ids]
            try:
                vectors = embedder.embed(texts)
            except AppError:
                vectors = []
            if len(vectors) == len(missing_ids):
                self.vectors.upsert(list(zip(missing_ids, vectors)), embedder.model_name)
                rebuilt = len(missing_ids)
        return {"removed": len(removed), "rebuilt": rebuilt, "approved": len(wanted)}

    def ask(self, user_id: str, payload: dict, is_admin: bool) -> dict:
        question = payload.get("question")
        exam = _exam(payload.get("examType"))
        fields = {}
        if not exam:
            fields["examType"] = "Choose IELTS or TOEFL."
        if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500:
            fields["question"] = "Enter a question of 1 to 500 characters."
        if fields:
            raise validation_error(fields)
        question = question.strip()
        settings = current_settings()
        with transaction():
            language = self._english_library()
            _require_prep_student(user_id, is_admin)
            documents = {
                document.Id: document
                for document in self.repository.list_documents(language.Id, exam)
                if document.ApprovalStatus == RAG_APPROVED
            }
            chunks = [
                chunk
                for chunk in self.repository.list_chunks(list(documents))
                if (chunk.ChunkText or "").strip()
            ]
        self.sync_vectors()
        preview = settings.llm_provider != "openai"
        if not chunks:
            return {
                "answer": (
                    f"No approved {exam} material is on file yet. "
                    "An admin can upload a passage from Exam prep."
                ),
                "citations": [],
                "preview": preview,
            }
        embedder = self._embeddings()
        selected = []
        try:
            query_vector = embedder.embed([question])[0]
            vector_ids = [chunk.ChromaVectorId for chunk in chunks if chunk.ChromaVectorId]
            ranked_ids = self.vectors.rank(vector_ids, query_vector, embedder.model_name, limit=3)
            by_vector = {chunk.ChromaVectorId: chunk for chunk in chunks}
            selected = [by_vector[vector_id] for vector_id in ranked_ids if vector_id in by_vector]
        except AppError:
            selected = []
        if not selected:
            selected = _lexical_rank(chunks, question)
        packet = {
            "examType": exam,
            "language": PREP_LANGUAGE_NAME,
            "question": question,
            "chunks": [
                {
                    "id": chunk.Id,
                    "title": documents[chunk.DocumentId].Title,
                    "text": clip(chunk.ChunkText, 700),
                }
                for chunk in selected
                if chunk.DocumentId in documents
            ],
        }
        allowed = {item["id"] for item in packet["chunks"]}
        try:
            parsed = call_json(
                self._llm(),
                system=_RAG_SYSTEM,
                user=json.dumps(packet, ensure_ascii=False),
                schema_name="rag_answer",
                validate=lambda payload: validate_rag_answer(payload, allowed),
                attempts=settings.llm_max_retries,
                timeout_seconds=settings.llm_timeout_seconds,
            )
        except AppError:
            top = selected[0]
            parsed = {
                "answer": clip(top.ChunkText, 320),
                "citationIds": [top.Id],
            }
            preview = True
        by_chunk = {chunk.Id: chunk for chunk in selected}
        citations = []
        for chunk_id in parsed["citationIds"]:
            chunk = by_chunk.get(chunk_id)
            if chunk is None:
                continue
            document = documents.get(chunk.DocumentId)
            citations.append(
                {
                    "chunkId": chunk.Id,
                    "documentTitle": document.Title if document else "",
                    "sourceTitle": document.SourceTitle if document else "",
                    "excerpt": clip(chunk.ChunkText, 180),
                }
            )
        return {"answer": parsed["answer"], "citations": citations, "preview": preview}

    def _document_body(self, document: RAGDocument, chunk_count: int) -> dict:
        return {
            "id": document.Id,
            "languageId": document.LanguageId,
            "title": document.Title,
            "sourceTitle": document.SourceTitle,
            "examType": document.ExamType,
            "version": document.Version,
            "approvalStatus": document.ApprovalStatus,
            "chunkCount": chunk_count,
        }
