"""Phase 3 review, retake, history, fallback, RAG lifecycle, and inactive tutor/MCP."""

import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from app.ai.assessment_generator import LlmAssessmentGenerator
from app.ai.fallback import FallbackAssessmentGenerator
from app.ai.mock_llm import MockLLMService
from app.ai.vector_store import LocalVectorStore
from app.config import Settings
from app.constants import ROLE_ADMIN, ROLE_STUDENT
from app.db import Session, get_engine, remove_session, transaction
from app.errors import AppError
from app.models.base import prepare_new, utcnow
from app.models.identity import Role, User, UserRole
from app.models.learning import (
    Chapter,
    Course,
    Language,
    LearningProgress,
    Lesson,
    PracticeAttempt,
    PracticeQuestion,
    UserLanguage,
)
from app.repositories.assessment import AssessmentRepository
from app.services.assessment_service import AssessmentService
from app.services.rag_service import RagService


def _settings(database_url: str) -> Settings:
    return Settings(
        secret_key="s" * 32,
        jwt_secret_key="j" * 32,
        database_url=database_url,
        cors_origins=("http://127.0.0.1:3000",),
        debug=False,
        llm_provider="mock",
        llm_model="",
        llm_base_url="",
        openai_api_key="",
        embedding_model="",
        llm_timeout_seconds=30,
        llm_max_retries=1,
    )


class BoomGenerator:
    def generate(self, context):
        raise AppError("The studio could not finish that request. Try again in a moment.", status=502, code="model_output")

    def evaluate(self, items):
        raise AppError("The studio could not finish that request. Try again in a moment.", status=502, code="model_output")


class Phase3Tests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        database = Path(self.folder.name) / "phase3.db"
        self.app = create_app(_settings("sqlite:///" + database.resolve().as_posix()))
        self.client = self.app.test_client()
        with self.app.app_context():
            self.ids = self._seed()
        login = self.client.post("/api/auth/login", json={"email": "phase3.student@example.com", "password": "Studio123"})
        self.assertEqual(login.status_code, 200)
        self.token = login.get_json()["token"]
        admin = self.client.post("/api/auth/login", json={"email": "phase3.admin@example.com", "password": "Studio123"})
        self.assertEqual(admin.status_code, 200)
        self.admin_token = admin.get_json()["token"]

    def tearDown(self):
        with self.app.app_context():
            remove_session()
            get_engine().dispose()
        self.folder.cleanup()

    def _headers(self, token=None):
        return {"Authorization": f"Bearer {token or self.token}"}

    def _seed(self):
        with transaction():
            student_role = prepare_new(Role(Name=ROLE_STUDENT))
            admin_role = prepare_new(Role(Name=ROLE_ADMIN))
            Session().add(student_role)
            Session().add(admin_role)
            Session().flush()
            user = prepare_new(
                User(
                    Email="phase3.student@example.com",
                    PasswordHash=generate_password_hash("Studio123"),
                    FirstName="Phase",
                    LastName="Three",
                )
            )
            admin = prepare_new(
                User(
                    Email="phase3.admin@example.com",
                    PasswordHash=generate_password_hash("Studio123"),
                    FirstName="Phase",
                    LastName="Admin",
                )
            )
            Session().add(user)
            Session().add(admin)
            Session().flush()
            Session().add(prepare_new(UserRole(UserId=user.Id, RoleId=student_role.Id)))
            Session().add(prepare_new(UserRole(UserId=admin.Id, RoleId=admin_role.Id)))
            language = prepare_new(Language(Code="es", Name="Spanish"))
            Session().add(language)
            Session().flush()
            Session().add(prepare_new(UserLanguage(UserId=user.Id, LanguageId=language.Id, EnrolledDate=utcnow())))
            course = prepare_new(Course(LanguageId=language.Id, Title="First Conversations", Level="Novice"))
            Session().add(course)
            Session().flush()
            chapter = prepare_new(Chapter(CourseId=course.Id, Title="Greetings"))
            Session().add(chapter)
            Session().flush()
            lesson = prepare_new(Lesson(ChapterId=chapter.Id, Title="Hello and goodbye", SequenceOrder=1))
            Session().add(lesson)
            Session().flush()
            question = prepare_new(
                PracticeQuestion(
                    LessonId=lesson.Id,
                    QuestionType="short_answer",
                    QuestionText="Type the Spanish word for hello.",
                    Options=None,
                    ExpectedAnswer="Hola",
                    DifficultyIndex=1,
                )
            )
            Session().add(question)
            Session().flush()
            Session().add(
                prepare_new(
                    PracticeAttempt(
                        UserId=user.Id,
                        PracticeQuestionId=question.Id,
                        SubmittedAnswer="Hola",
                        IsCorrect=True,
                        AttemptDate=utcnow(),
                    )
                )
            )
            Session().add(
                prepare_new(LearningProgress(UserId=user.Id, LessonId=lesson.Id, IsCompleted=True, CompletedAt=utcnow()))
            )
            Session().flush()
            return {"user": user.Id, "course": course.Id, "question": question.Id, "lesson": lesson.Id}

    def _answers(self, questions, *, correct: bool):
        answers = []
        for question in questions:
            if question["questionType"] == "multiple_choice":
                choice = question["options"][0] if correct else question["options"][-1]
                answers.append({"questionId": question["id"], "submittedAnswer": choice})
            else:
                answers.append({"questionId": question["id"], "submittedAnswer": "Hola" if correct else "nope"})
        return answers

    def _fail_assessment(self):
        started = self.client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(started.status_code, 201)
        payload = started.get_json()
        scored = self.client.post(
            f"/api/courses/{self.ids['course']}/assessment/responses",
            headers=self._headers(),
            json={"assessmentId": payload["assessmentId"], "answers": self._answers(payload["questions"], correct=False)},
        )
        self.assertEqual(scored.status_code, 200)
        return scored.get_json()

    def test_fail_starts_mandatory_review_and_locks_retake(self):
        result = self._fail_assessment()
        self.assertFalse(result["ratings"]["passed"])
        overview = self.client.get(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        gate = overview.get_json()["gate"]
        self.assertTrue(gate["reviewRequired"])
        self.assertFalse(gate["retakeOpen"])
        self.assertFalse(gate["open"])
        blocked = self.client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(blocked.get_json()["error"]["code"], "retake_locked")

    def test_review_sitting_unlocks_retake_and_history_persists(self):
        first = self._fail_assessment()
        practice = self.client.post(
            "/api/practice/attempts",
            headers=self._headers(),
            json={"practiceQuestionId": self.ids["question"], "submittedAnswer": "Hola"},
        )
        self.assertEqual(practice.status_code, 201)
        overview = self.client.get(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        gate = overview.get_json()["gate"]
        self.assertTrue(gate["reviewSittingComplete"])
        self.assertGreaterEqual(gate["reviewSittingPercent"], 70)
        self.assertTrue(gate["retakeOpen"])
        retake = self.client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(retake.status_code, 201)
        payload = retake.get_json()
        self.assertNotEqual(payload["assessmentId"], first["assessmentId"])
        scored = self.client.post(
            f"/api/courses/{self.ids['course']}/assessment/responses",
            headers=self._headers(),
            json={"assessmentId": payload["assessmentId"], "answers": self._answers(payload["questions"], correct=True)},
        )
        self.assertEqual(scored.status_code, 200)
        history = self.client.get(f"/api/courses/{self.ids['course']}/assessment/history", headers=self._headers())
        self.assertEqual(history.status_code, 200)
        rows = history.get_json()["history"]
        completed = [row for row in rows if row["status"] == "completed"]
        self.assertEqual(len(completed), 2)
        stored = self.client.get(f"/api/courses/{self.ids['course']}/assessment/result", headers=self._headers())
        self.assertEqual(stored.status_code, 200)
        self.assertEqual(len(stored.get_json()["history"]), 2)

    def test_openai_fallback_uses_preview_without_network(self):
        settings = _settings("sqlite://")
        generator = FallbackAssessmentGenerator(BoomGenerator(), settings)
        questions = generator.generate(
            {
                "language": "Spanish",
                "level": "Novice",
                "courseTitle": "First Conversations",
                "lessonTitles": ["Hello and goodbye"],
                "recentAttempts": [],
            }
        )
        self.assertTrue(generator.used_fallback)
        self.assertEqual(len(questions), 6)
        preview = LlmAssessmentGenerator(MockLLMService(), settings)
        self.assertEqual(len(preview.generate({"lessonTitles": ["Hello and goodbye"]})), 6)

    def test_rag_lifecycle_purges_superseded_vectors(self):
        first = (
            "The reading section asks about a holiday timetable for the library desk. "
            "Candidates should note the opening hours and the late return rule."
        )
        second = (
            "The speaking section asks for a short written line about a weekend plan. "
            "Keep the answer inside the uploaded prep passage and do not invent a score."
        )
        upload = self.client.post(
            "/api/prep/documents",
            headers=self._headers(self.admin_token),
            json={"title": "Holiday hours", "sourceTitle": "Desk notes", "examType": "IELTS", "text": first},
        )
        self.assertEqual(upload.status_code, 201)
        again = self.client.post(
            "/api/prep/documents",
            headers=self._headers(self.admin_token),
            json={"title": "Weekend plan", "sourceTitle": "Desk notes", "examType": "IELTS", "text": second},
        )
        self.assertEqual(again.status_code, 201)
        listed = self.client.get("/api/prep/documents?examType=IELTS", headers=self._headers())
        self.assertEqual(listed.status_code, 200)
        titles = [row["title"] for row in listed.get_json()["documents"]]
        self.assertEqual(titles, ["Weekend plan"])
        with self.app.app_context():
            store = LocalVectorStore(Path(self.folder.name) / "unused.json")
            service = RagService(vectors=store)
            report = service.sync_vectors()
            self.assertGreaterEqual(report["approved"], 1)

    def test_tutor_and_mcp_stay_inactive(self):
        tutor = self.client.get("/api/future/tutor", headers=self._headers())
        mcp = self.client.get("/api/future/mcp", headers=self._headers())
        self.assertEqual(tutor.status_code, 200)
        self.assertFalse(tutor.get_json()["active"])
        self.assertEqual(mcp.status_code, 200)
        self.assertFalse(mcp.get_json()["active"])
        blocked = self.client.post("/api/future/tutor", headers=self._headers())
        self.assertEqual(blocked.status_code, 501)
        self.assertEqual(blocked.get_json()["error"]["code"], "inactive")


if __name__ == "__main__":
    unittest.main()
