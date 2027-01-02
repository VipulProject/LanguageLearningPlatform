"""Assessment generation against fake model payloads. No network."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.ai.assessment_generator import LlmAssessmentGenerator
from app.ai.contracts import validate_questions
from app.ai.errors import MODEL_RETRY_MESSAGE, MODEL_TIMEOUT_MESSAGE, MODEL_UNAVAILABLE_MESSAGE
from app.ai.json_call import call_json
from app.ai.mock_llm import MockLLMService
from app.ai.openai_embeddings import OpenAIEmbeddingService
from app.ai.openai_llm import OpenAILLMService
from app.ai.schemas import normalize_model_payload, response_format
from app.errors import AppError


def _settings(**overrides):
    values = {
        "secret_key": "s" * 32,
        "jwt_secret_key": "j" * 32,
        "database_url": "sqlite://",
        "cors_origins": ("http://127.0.0.1:3000",),
        "debug": False,
        "llm_provider": "openai",
        "llm_model": "gpt-4o-mini",
        "llm_base_url": "",
        "openai_api_key": "sk-test-not-a-real-key-value",
        "embedding_model": "text-embedding-3-small",
        "llm_timeout_seconds": 30,
        "llm_max_retries": 1,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _question(**overrides):
    item = {
        "skillDimension": "Reading",
        "questionType": "multiple_choice",
        "questionText": "Which greeting did the lesson use?",
        "options": ["Hola", "Adios", "Gracias"],
        "expectedAnswerRubric": "Hola",
        "acceptedAnswers": ["Hola"],
        "difficulty": 1,
    }
    item.update(overrides)
    return item


def _valid_questions():
    return {
        "questions": [
            _question(),
            _question(
                questionText="Which word means please?",
                options=["Por favor", "De nada", "Buenas noches"],
                expectedAnswerRubric="Por favor",
                acceptedAnswers=["Por favor"],
                difficulty=2,
            ),
            _question(
                skillDimension="Writing",
                questionType="short_answer",
                questionText="Type the Spanish word for hello.",
                options=None,
                expectedAnswerRubric="Hola",
                acceptedAnswers=["Hola"],
            ),
            _question(
                skillDimension="Writing",
                questionType="short_answer",
                questionText="Type the title of one lesson you completed.",
                options=None,
                expectedAnswerRubric="Hello and goodbye",
                acceptedAnswers=["Hello and goodbye"],
                difficulty=2,
            ),
            _question(
                skillDimension="Speaking",
                questionType="short_answer",
                questionText="Speaking is written here. Type a short hello you would say.",
                options=None,
                expectedAnswerRubric="Hola",
                acceptedAnswers=["Hola"],
                difficulty=2,
            ),
            _question(
                skillDimension="Speaking",
                questionType="short_answer",
                questionText="Type one sentence you would say after this course.",
                options=None,
                expectedAnswerRubric="First Conversations",
                acceptedAnswers=["First Conversations"],
                difficulty=2,
            ),
        ]
    }


class FakeLLM:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def complete_json(self, *, system, user, schema_name, timeout_seconds):
        self.calls.append(
            {
                "system": system,
                "user": user,
                "schema_name": schema_name,
                "timeout_seconds": timeout_seconds,
            }
        )
        return self.payload


class AssessmentGenerationTests(unittest.TestCase):
    def test_preview_questions_still_validate(self):
        payload = MockLLMService().complete_json(
            system="",
            user=json.dumps(
                {
                    "language": "Spanish",
                    "level": "Novice",
                    "courseTitle": "First Conversations",
                    "lessonTitles": ["Hello and goodbye"],
                    "recentAttempts": [],
                }
            ),
            schema_name="assessment_questions",
            timeout_seconds=30,
        )
        questions = validate_questions(payload)
        self.assertEqual(len(questions), 6)
        self.assertEqual({item["skillDimension"] for item in questions}, {"Reading", "Writing", "Speaking"})

    def test_valid_fake_payload_generates(self):
        generator = LlmAssessmentGenerator(FakeLLM(_valid_questions()), _settings())
        questions = generator.generate({"language": "Spanish", "level": "Novice"})
        self.assertEqual(len(questions), 6)
        self.assertTrue(all("star" not in item for item in questions))
        self.assertEqual(questions[0]["expectedAnswerRubric"], "Hola")
        self.assertIn("Hola", questions[0]["options"])

    def test_nested_wrapper_is_unwrapped_then_validated(self):
        wrapped = {"assessment_questions": _valid_questions()}
        generator = LlmAssessmentGenerator(FakeLLM(wrapped), _settings())
        questions = generator.generate({"language": "Spanish"})
        self.assertEqual(len(questions), 6)

    def test_top_level_question_list_is_wrapped_then_validated(self):
        generator = LlmAssessmentGenerator(FakeLLM(_valid_questions()["questions"]), _settings())
        questions = generator.generate({"language": "Spanish"})
        self.assertEqual(len(questions), 6)

    def test_prompt_includes_schema_and_example(self):
        llm = FakeLLM(_valid_questions())
        LlmAssessmentGenerator(llm, _settings()).generate({"language": "Spanish"})
        system = llm.calls[0]["system"]
        self.assertIn("expectedAnswerRubric must be exactly one of the option strings", system)
        self.assertIn('"skillDimension":"Reading"', system)
        self.assertIn("Example:", system)
        self.assertEqual(llm.calls[0]["schema_name"], "assessment_questions")

    def test_rubric_missing_from_options_is_rejected(self):
        payload = _valid_questions()
        payload["questions"][0]["expectedAnswerRubric"] = "The learner should greet in Spanish."
        generator = LlmAssessmentGenerator(FakeLLM(payload), _settings())
        with self.assertRaises(AppError) as raised:
            generator.generate({"language": "Spanish"})
        self.assertEqual(raised.exception.code, "model_output")

    def test_lowercase_skill_is_rejected(self):
        payload = _valid_questions()
        payload["questions"][0]["skillDimension"] = "reading"
        generator = LlmAssessmentGenerator(FakeLLM(payload), _settings())
        with self.assertRaises(AppError) as raised:
            generator.generate({"language": "Spanish"})
        self.assertEqual(raised.exception.status, 502)

    def test_object_options_are_rejected(self):
        payload = _valid_questions()
        payload["questions"][0]["options"] = [
            {"text": "Hola", "correct": True},
            {"text": "Adios", "correct": False},
            {"text": "Gracias", "correct": False},
        ]
        generator = LlmAssessmentGenerator(FakeLLM(payload), _settings())
        with self.assertRaises(AppError):
            generator.generate({"language": "Spanish"})

    def test_missing_skill_coverage_is_rejected(self):
        payload = _valid_questions()
        for item in payload["questions"]:
            if item["skillDimension"] == "Speaking":
                item["skillDimension"] = "Writing"
        generator = LlmAssessmentGenerator(FakeLLM(payload), _settings())
        with self.assertRaises(AppError):
            generator.generate({"language": "Spanish"})

    def test_evaluation_fake_payload_still_maps_scores(self):
        llm = FakeLLM(
            {
                "evaluations": [
                    {"questionId": "q1", "score": 100, "notes": "The submitted answer matches."},
                    {"questionId": "q2", "score": 40, "notes": "The submitted answer is incomplete."},
                ]
            }
        )
        rows = LlmAssessmentGenerator(llm, _settings()).evaluate(
            [{"id": "q1"}, {"id": "q2"}]
        )
        self.assertEqual([row["questionId"] for row in rows], ["q1", "q2"])
        self.assertEqual(rows[0]["score"], 100.0)


class SchemaHelperTests(unittest.TestCase):
    def test_structured_output_format_is_strict(self):
        fmt = response_format("assessment_questions")
        self.assertEqual(fmt["type"], "json_schema")
        self.assertTrue(fmt["json_schema"]["strict"])
        self.assertEqual(fmt["json_schema"]["name"], "assessment_questions")
        schema = fmt["json_schema"]["schema"]
        self.assertEqual(schema["required"], ["questions"])
        item = schema["properties"]["questions"]["items"]
        self.assertFalse(item["additionalProperties"])
        self.assertIn("expectedAnswerRubric", item["required"])

    def test_unknown_schema_keeps_json_object_mode(self):
        self.assertEqual(response_format("other"), {"type": "json_object"})

    def test_unwrap_does_not_invent_question_fields(self):
        payload = {"wrapper": {"questions": [{"skillDimension": "reading"}]}}
        unwrapped = normalize_model_payload(payload, "assessment_questions")
        with self.assertRaises(ValueError):
            validate_questions(unwrapped)


class OpenAIClientTests(unittest.TestCase):
    def test_complete_json_requests_strict_schema_without_network(self):
        captured = {}

        class FakeCompletions:
            def create(self, **kwargs):
                captured.update(kwargs)
                message = SimpleNamespace(content=json.dumps(_valid_questions()))
                choice = SimpleNamespace(message=message)
                return SimpleNamespace(choices=[choice])

        class FakeOpenAI:
            def __init__(self, **kwargs):
                captured["client"] = kwargs
                self.chat = SimpleNamespace(completions=FakeCompletions())

        with patch("openai.OpenAI", FakeOpenAI):
            payload = OpenAILLMService(_settings()).complete_json(
                system="Return JSON.",
                user="{}",
                schema_name="assessment_questions",
                timeout_seconds=12,
            )
        self.assertEqual(captured["response_format"]["type"], "json_schema")
        self.assertTrue(captured["response_format"]["json_schema"]["strict"])
        self.assertEqual(captured["model"], "gpt-4o-mini")
        self.assertEqual(captured["client"]["max_retries"], 0)
        self.assertNotIn("sk-test-not-a-real-key-value", json.dumps(payload))
        questions = validate_questions(payload)
        self.assertEqual(len(questions), 6)
        self.assertEqual(captured["client"]["timeout"], 12.0)

    def test_timeout_rate_limit_network_and_invalid_json_stay_friendly(self):
        cases = [
            (type("APITimeoutError", (Exception,), {})(), "timeout"),
            (type("RateLimitError", (Exception,), {"status_code": 429})(), "rate_limit"),
            (type("APIConnectionError", (Exception,), {})(), "network"),
        ]
        for error, kind in cases:
            class FakeCompletions:
                def create(self, **_kwargs):
                    raise error

            class FakeOpenAI:
                def __init__(self, **_kwargs):
                    self.chat = SimpleNamespace(completions=FakeCompletions())

            with patch("openai.OpenAI", FakeOpenAI):
                with self.assertRaises(Exception) as raised:
                    OpenAILLMService(_settings()).complete_json(
                        system="Return JSON.",
                        user="{}",
                        schema_name="assessment_questions",
                        timeout_seconds=5,
                    )
            self.assertEqual(raised.exception.kind, kind)
            self.assertNotIn("sk-test", str(raised.exception))

        class BadJsonCompletions:
            def create(self, **_kwargs):
                message = SimpleNamespace(content="not-json")
                return SimpleNamespace(choices=[SimpleNamespace(message=message)])

        class BadJsonOpenAI:
            def __init__(self, **_kwargs):
                self.chat = SimpleNamespace(completions=BadJsonCompletions())

        with patch("openai.OpenAI", BadJsonOpenAI):
            with self.assertRaises(Exception) as raised:
                OpenAILLMService(_settings()).complete_json(
                    system="Return JSON.",
                    user="{}",
                    schema_name="assessment_questions",
                    timeout_seconds=5,
                )
        self.assertEqual(raised.exception.kind, "invalid")

    def test_missing_package_and_rejected_key_hide_provider_detail(self):
        import builtins

        real_import = builtins.__import__

        def missing_openai(name, *args, **kwargs):
            if name == "openai":
                raise ImportError("No module named openai")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", missing_openai):
            with self.assertRaises(AppError) as raised:
                OpenAILLMService(_settings()).complete_json(
                    system="Return JSON.",
                    user="{}",
                    schema_name="assessment_questions",
                    timeout_seconds=5,
                )
        self.assertEqual(raised.exception.message, MODEL_UNAVAILABLE_MESSAGE)
        self.assertNotIn("openai package", raised.exception.message.lower())

        class AuthError(Exception):
            status_code = 401

        class FakeCompletions:
            def create(self, **_kwargs):
                raise AuthError("Incorrect API key provided: sk-test-not-a-real-key-value")

        class FakeOpenAI:
            def __init__(self, **_kwargs):
                self.chat = SimpleNamespace(completions=FakeCompletions())

        with patch("openai.OpenAI", FakeOpenAI):
            with self.assertRaises(AppError) as raised:
                OpenAILLMService(_settings()).complete_json(
                    system="Return JSON.",
                    user="{}",
                    schema_name="assessment_questions",
                    timeout_seconds=5,
                )
        self.assertEqual(raised.exception.message, MODEL_UNAVAILABLE_MESSAGE)
        self.assertNotIn("sk-test", raised.exception.message)
        self.assertNotIn("backend/.env", raised.exception.message)

    def test_call_json_maps_timeout_without_raw_provider_text(self):
        class TimeoutLLM:
            def complete_json(self, **_kwargs):
                raise TimeoutError("request timed out talking to api.openai.com")

        with self.assertRaises(AppError) as raised:
            call_json(
                TimeoutLLM(),
                system="",
                user="{}",
                schema_name="assessment_questions",
                validate=lambda payload: payload,
                attempts=1,
                timeout_seconds=5,
            )
        self.assertEqual(raised.exception.message, MODEL_RETRY_MESSAGE)
        self.assertNotIn("openai.com", raised.exception.message)

        class KindTimeoutLLM:
            def complete_json(self, **_kwargs):
                from app.ai.errors import LLMOutputError

                raise LLMOutputError("APITimeoutError", kind="timeout")

        with self.assertRaises(AppError) as raised:
            call_json(
                KindTimeoutLLM(),
                system="",
                user="{}",
                schema_name="assessment_questions",
                validate=lambda payload: payload,
                attempts=1,
                timeout_seconds=5,
            )
        self.assertEqual(raised.exception.message, MODEL_TIMEOUT_MESSAGE)
        self.assertEqual(raised.exception.code, "model_timeout")

    def test_embedding_failure_hides_raw_provider_text(self):
        class BoomEmbeddings:
            def create(self, **_kwargs):
                raise type("APIConnectionError", (Exception,), {})("failed to connect to api.openai.com")

        class FakeOpenAI:
            def __init__(self, **_kwargs):
                self.embeddings = BoomEmbeddings()

        with patch("openai.OpenAI", FakeOpenAI):
            with self.assertRaises(AppError) as raised:
                OpenAIEmbeddingService(_settings()).embed(["hola"])
        self.assertEqual(raised.exception.message, MODEL_RETRY_MESSAGE)
        self.assertNotIn("openai.com", raised.exception.message)
        self.assertNotIn("sk-test", raised.exception.message)


if __name__ == "__main__":
    unittest.main()
