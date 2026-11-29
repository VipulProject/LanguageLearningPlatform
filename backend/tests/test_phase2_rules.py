"""Phase 2 rules that do not need the database."""

import tempfile
import unittest
from pathlib import Path

from app.ai.chunking import chunk_text
from app.ai.contracts import validate_questions
from app.ai.mock_embeddings import MockEmbeddingService
from app.ai.mock_llm import MockLLMService
from app.ai.vector_store import LocalVectorStore
from app.services.learner_context import bound_context, estimate_tokens
from app.services.rating import map_ratings, stars_from_percent


class RatingTests(unittest.TestCase):
    def test_star_bands(self):
        self.assertEqual([stars_from_percent(value) for value in (0, 40, 55, 70, 85)], [1, 2, 3, 4, 5])

    def test_pass_is_three_stars_from_question_scores(self):
        passed = map_ratings([("Reading", 90), ("Writing", 80), ("Speaking", 60)])
        self.assertGreaterEqual(passed["overall"], 3)
        self.assertTrue(passed["passed"])
        failed = map_ratings([("Reading", 20), ("Writing", 20), ("Speaking", 20)])
        self.assertEqual(failed["overall"], 1)
        self.assertFalse(failed["passed"])


class ContextTests(unittest.TestCase):
    def test_context_keeps_the_newest_attempts_inside_the_budget(self):
        attempts = [
            {"question": "q" * 400, "submitted": "a" * 200, "correct": False, "expected": "e" * 80}
            for _ in range(80)
        ]
        bounded = bound_context(
            {
                "language": "Spanish",
                "level": "Novice",
                "courseTitle": "First Conversations",
                "lessonTitles": ["Hello and goodbye"],
                "recentAttempts": attempts,
            }
        )
        self.assertLessEqual(len(bounded["recentAttempts"]), 50)
        self.assertLessEqual(estimate_tokens(bounded), 1500)
        self.assertEqual(bounded["recentAttempts"][0]["question"][:1], "q")


class ModelContractTests(unittest.TestCase):
    def test_preview_questions_cover_every_skill(self):
        payload = MockLLMService().complete_json(
            system="",
            user=(
                '{"language":"Spanish","level":"Novice","courseTitle":"First Conversations",'
                '"lessonTitles":["Hello and goodbye","Please and thanks"],'
                '"recentAttempts":[{"question":"What does Hola mean?","submitted":"Thanks",'
                '"correct":false,"expected":"Hello"}]}'
            ),
            schema_name="assessment_questions",
            timeout_seconds=30,
        )
        questions = validate_questions(payload)
        self.assertEqual({item["skillDimension"] for item in questions}, {"Reading", "Writing", "Speaking"})
        self.assertTrue(all("star" not in item for item in questions))

    def test_preview_embeddings_rank_a_matching_chunk(self):
        embedder = MockEmbeddingService()
        library = embedder.embed(
            [
                "The reading section asks about a holiday timetable.",
                "Speaking practice is a short written line.",
            ]
        )
        query = embedder.embed(["When is the holiday timetable discussed?"])[0]
        with tempfile.TemporaryDirectory() as folder:
            store = LocalVectorStore(Path(folder) / "vector_index.json")
            store.upsert([("holiday", library[0]), ("speaking", library[1])], embedder.model_name)
            ranked = store.rank(["holiday", "speaking"], query, embedder.model_name)
        self.assertEqual(ranked[0], "holiday")


class ChunkTests(unittest.TestCase):
    def test_long_text_splits_with_an_overlap(self):
        sentence = "Candidates read a short notice about the library. "
        chunks = chunk_text(sentence * 40, size=200, overlap=40)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 240 for chunk in chunks))


if __name__ == "__main__":
    unittest.main()
