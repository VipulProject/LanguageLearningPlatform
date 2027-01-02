"""Assessment start, score, and store against a temporary database. Mock provider only."""

import tempfile
import unittest
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from app.config import Settings
from app.constants import ROLE_STUDENT
from app.db import Session, get_engine, remove_session, transaction
from app.errors import AppError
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
from app.models.base import prepare_new, utcnow
from app.repositories.assessment import AssessmentRepository
from app.services.assessment_service import AssessmentService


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


class AssessmentFlowTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        database = Path(self.folder.name) / "flow.db"
        self.app = create_app(_settings("sqlite:///" + database.resolve().as_posix()))
        self.client = self.app.test_client()
        with self.app.app_context():
            self.ids = self._seed_ready_course()
            login = self.client.post(
                "/api/auth/login",
                json={"email": "ready.student@example.com", "password": "Studio123"},
            )
            self.assertEqual(login.status_code, 200)
            self.token = login.get_json()["token"]

    def tearDown(self):
        with self.app.app_context():
            remove_session()
            get_engine().dispose()
        self.folder.cleanup()

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    def _seed_ready_course(self):
        with transaction():
            role = prepare_new(Role(Name=ROLE_STUDENT))
            Session().add(role)
            Session().flush()
            user = prepare_new(
                User(
                    Email="ready.student@example.com",
                    PasswordHash=generate_password_hash("Studio123"),
                    FirstName="Ready",
                    LastName="Student",
                )
            )
            Session().add(user)
            Session().flush()
            Session().add(prepare_new(UserRole(UserId=user.Id, RoleId=role.Id)))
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
                prepare_new(
                    LearningProgress(
                        UserId=user.Id,
                        LessonId=lesson.Id,
                        IsCompleted=True,
                        CompletedAt=utcnow(),
                    )
                )
            )
            Session().flush()
            return {"user": user.Id, "course": course.Id}

    def test_failed_generation_does_not_store_an_attempt(self):
        with self.app.app_context():
            service = AssessmentService(generator=BoomGenerator())
            with self.assertRaises(AppError) as raised:
                service.start(self.ids["user"], self.ids["course"])
            self.assertEqual(raised.exception.status, 502)
            self.assertIsNone(AssessmentRepository().latest_for_course(self.ids["user"], self.ids["course"]))

        started = self.client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(started.status_code, 201)
        body = started.get_json()
        self.assertEqual(body["status"], "ready")
        self.assertGreaterEqual(len(body["questions"]), 4)

    def test_complete_start_submit_and_store_result(self):
        overview = self.client.get(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(overview.status_code, 200)
        gate = overview.get_json()["gate"]
        self.assertTrue(gate["open"])
        self.assertTrue(gate["lessonsComplete"])
        self.assertGreaterEqual(gate["practicePercent"], 70)

        started = self.client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(started.status_code, 201)
        payload = started.get_json()
        answers = []
        for question in payload["questions"]:
            if question["questionType"] == "multiple_choice":
                answers.append({"questionId": question["id"], "submittedAnswer": question["options"][0]})
            else:
                answers.append({"questionId": question["id"], "submittedAnswer": "Hola"})
        scored = self.client.post(
            f"/api/courses/{self.ids['course']}/assessment/responses",
            headers=self._headers(),
            json={"assessmentId": payload["assessmentId"], "answers": answers},
        )
        self.assertEqual(scored.status_code, 200)
        result = scored.get_json()
        self.assertEqual(result["status"], "completed")
        self.assertIn("overall", result["ratings"])
        self.assertTrue(result["questions"])

        stored = self.client.get(f"/api/courses/{self.ids['course']}/assessment/result", headers=self._headers())
        self.assertEqual(stored.status_code, 200)
        self.assertEqual(stored.get_json()["assessmentId"], payload["assessmentId"])

        with self.app.app_context():
            with transaction():
                row = AssessmentRepository().get_result(payload["assessmentId"])
                self.assertIsNotNone(row)
                assessment = AssessmentRepository().get(payload["assessmentId"])
                self.assertEqual(assessment.Status, "completed")

        progress = self.client.get(f"/api/courses/{self.ids['course']}/progress", headers=self._headers())
        self.assertEqual(progress.status_code, 200)
        self.assertEqual(progress.get_json()["course"]["lessonsCompleted"], 1)

    def test_failed_evaluation_keeps_the_ready_attempt(self):
        started = self.client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers())
        self.assertEqual(started.status_code, 201)
        payload = started.get_json()
        answers = []
        for question in payload["questions"]:
            submitted = question["options"][0] if question["questionType"] == "multiple_choice" else "Hola"
            answers.append({"questionId": question["id"], "submittedAnswer": submitted})

        with self.app.app_context():
            service = AssessmentService(generator=BoomGenerator())
            with self.assertRaises(AppError):
                service.submit(
                    self.ids["user"],
                    self.ids["course"],
                    {"assessmentId": payload["assessmentId"], "answers": answers},
                )
            with transaction():
                assessment = AssessmentRepository().get(payload["assessmentId"])
                self.assertEqual(assessment.Status, "ready")
                self.assertIsNone(AssessmentRepository().get_result(payload["assessmentId"]))
                self.assertEqual(AssessmentRepository().list_responses(payload["assessmentId"]), [])

        scored = self.client.post(
            f"/api/courses/{self.ids['course']}/assessment/responses",
            headers=self._headers(),
            json={"assessmentId": payload["assessmentId"], "answers": answers},
        )
        self.assertEqual(scored.status_code, 200)
        self.assertEqual(scored.get_json()["status"], "completed")


if __name__ == "__main__":
    unittest.main()
