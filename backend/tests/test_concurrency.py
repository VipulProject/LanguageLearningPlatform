"""Concurrent assessment, practice, and progress writes from several clients."""

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import create_app
from app.config import Settings
from app.constants import ROLE_STUDENT
from app.db import Session, get_engine, remove_session, transaction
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
from app.repositories.practice import PracticeRepository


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


class ConcurrencyTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        database = Path(self.folder.name) / "concurrent.db"
        self.app = create_app(_settings("sqlite:///" + database.resolve().as_posix()))
        with self.app.app_context():
            self.ids = self._seed()
        self.tokens = {
            "one": self._login("one.student@example.com"),
            "two": self._login("two.student@example.com"),
        }

    def tearDown(self):
        with self.app.app_context():
            remove_session()
            get_engine().dispose()
        self.folder.cleanup()

    def _login(self, email):
        client = self.app.test_client()
        response = client.post("/api/auth/login", json={"email": email, "password": "Studio123"})
        self.assertEqual(response.status_code, 200)
        return response.get_json()["token"]

    def _headers(self, who):
        return {"Authorization": f"Bearer {self.tokens[who]}"}

    def _seed_student(self, role_id, email, language_id, course_id, lesson_id, question_id):
        user = prepare_new(
            User(
                Email=email,
                PasswordHash=generate_password_hash("Studio123"),
                FirstName="Concurrent",
                LastName="Student",
            )
        )
        Session().add(user)
        Session().flush()
        Session().add(prepare_new(UserRole(UserId=user.Id, RoleId=role_id)))
        Session().add(prepare_new(UserLanguage(UserId=user.Id, LanguageId=language_id, EnrolledDate=utcnow())))
        Session().add(
            prepare_new(
                PracticeAttempt(
                    UserId=user.Id,
                    PracticeQuestionId=question_id,
                    SubmittedAnswer="Hola",
                    IsCorrect=True,
                    AttemptDate=utcnow(),
                )
            )
        )
        Session().add(
            prepare_new(LearningProgress(UserId=user.Id, LessonId=lesson_id, IsCompleted=True, CompletedAt=utcnow()))
        )
        Session().flush()
        return user.Id

    def _seed(self):
        with transaction():
            role = prepare_new(Role(Name=ROLE_STUDENT))
            Session().add(role)
            Session().flush()
            language = prepare_new(Language(Code="es", Name="Spanish"))
            Session().add(language)
            Session().flush()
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
            one = self._seed_student(role.Id, "one.student@example.com", language.Id, course.Id, lesson.Id, question.Id)
            two = self._seed_student(role.Id, "two.student@example.com", language.Id, course.Id, lesson.Id, question.Id)
            return {
                "one": one,
                "two": two,
                "course": course.Id,
                "lesson": lesson.Id,
                "question": question.Id,
            }

    def _start(self, who):
        client = self.app.test_client()
        return client.post(f"/api/courses/{self.ids['course']}/assessment", headers=self._headers(who))

    def test_two_students_can_start_at_the_same_time(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self._start, "one")
            second = pool.submit(self._start, "two")
            responses = [first.result(), second.result()]
        self.assertEqual(sorted(response.status_code for response in responses), [201, 201])
        ids = {response.get_json()["assessmentId"] for response in responses}
        self.assertEqual(len(ids), 2)

    def test_same_student_two_tabs_share_one_attempt(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(self._start, "one") for _ in range(4)]
            responses = [future.result() for future in futures]
        successes = [response for response in responses if response.status_code in {200, 201}]
        self.assertGreaterEqual(len(successes), 1)
        assessment_ids = {response.get_json()["assessmentId"] for response in successes}
        self.assertEqual(len(assessment_ids), 1)
        with self.app.app_context():
            with transaction():
                rows = AssessmentRepository().list_for_course(self.ids["one"], self.ids["course"])
                live = [row for row in rows if row.Status in {"ready", "generating", "scoring"}]
                self.assertEqual(len(live), 1)

    def test_double_submit_stores_one_result(self):
        started = self._start("one")
        self.assertEqual(started.status_code, 201)
        payload = started.get_json()
        answers = []
        for question in payload["questions"]:
            submitted = question["options"][0] if question["questionType"] == "multiple_choice" else "Hola"
            answers.append({"questionId": question["id"], "submittedAnswer": submitted})

        def submit():
            client = self.app.test_client()
            return client.post(
                f"/api/courses/{self.ids['course']}/assessment/responses",
                headers=self._headers("one"),
                json={"assessmentId": payload["assessmentId"], "answers": answers},
            )

        with ThreadPoolExecutor(max_workers=3) as pool:
            responses = [future.result() for future in [pool.submit(submit) for _ in range(3)]]
        completed = [response for response in responses if response.status_code == 200]
        self.assertGreaterEqual(len(completed), 1)
        result_ids = {response.get_json()["assessmentId"] for response in completed}
        self.assertEqual(result_ids, {payload["assessmentId"]})
        with self.app.app_context():
            with transaction():
                self.assertIsNotNone(AssessmentRepository().get_result(payload["assessmentId"]))
                self.assertEqual(
                    len(AssessmentRepository().list_responses(payload["assessmentId"])),
                    len(payload["questions"]),
                )

    def test_concurrent_practice_and_progress_stay_consistent(self):
        def attempt():
            client = self.app.test_client()
            return client.post(
                "/api/practice/attempts",
                headers=self._headers("one"),
                json={"practiceQuestionId": self.ids["question"], "submittedAnswer": "Hola"},
            )

        def complete():
            client = self.app.test_client()
            return client.post(f"/api/lessons/{self.ids['lesson']}/complete", headers=self._headers("one"))

        with ThreadPoolExecutor(max_workers=4) as pool:
            attempts = [future.result() for future in [pool.submit(attempt) for _ in range(3)]]
            completions = [future.result() for future in [pool.submit(complete) for _ in range(2)]]
        self.assertTrue(all(response.status_code == 201 for response in attempts))
        self.assertTrue(all(response.status_code == 200 for response in completions))
        with self.app.app_context():
            with transaction():
                count = PracticeRepository().count_attempts(self.ids["one"], self.ids["question"])
                self.assertEqual(count, 4)


if __name__ == "__main__":
    unittest.main()
