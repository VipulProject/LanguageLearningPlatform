"""Import every model so metadata is complete before create_all."""

from app.models.assessment import Assessment, AssessmentQuestion, AssessmentResponse, AssessmentResult
from app.models.base import Base, BaseAuditModel
from app.models.future import Conversation, ConversationMessage, TutorFeedback, TutorProfile, TutorSession
from app.models.identity import Role, User, UserRole
from app.models.learning import (
    Chapter,
    Course,
    Language,
    LearningProgress,
    Lesson,
    LessonMedia,
    PracticeAttempt,
    PracticeQuestion,
    UserLanguage,
)
from app.models.rag import RAGDocument, RAGDocumentChunk

__all__ = [
    "Assessment",
    "AssessmentQuestion",
    "AssessmentResponse",
    "AssessmentResult",
    "Base",
    "BaseAuditModel",
    "Chapter",
    "Conversation",
    "ConversationMessage",
    "Course",
    "Language",
    "LearningProgress",
    "Lesson",
    "LessonMedia",
    "PracticeAttempt",
    "PracticeQuestion",
    "RAGDocument",
    "RAGDocumentChunk",
    "Role",
    "TutorFeedback",
    "TutorProfile",
    "TutorSession",
    "User",
    "UserLanguage",
    "UserRole",
]
