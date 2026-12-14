import unittest
from unittest.mock import Mock
from core.knowledge_retrieval import KnowledgeRetrieval


class ScientificRelevanceTests(unittest.TestCase):

    def setUp(self):
        self.ethics = Mock()
        self.ethics.is_shutdown.return_value = False
        self.ethics.detect_private_information.return_value = False
        self.ethics.authorize.return_value = {"allowed": True}

        self.library = Mock()

        self.engine = KnowledgeRetrieval(
            library=self.library,
            memory=Mock(),
            graph=Mock(),
            conversation=Mock(),
            ethics=self.ethics
        )

        self.black_holes = {
            "id": 7,
            "title": "Black Holes",
            "category": "Astronomy",
            "domain": "Scientific advancement",
            "content": "Black holes may form through gravitational collapse.",
            "keywords": "gravity black hole spacetime",
            "source": "https://science.nasa.gov/universe/black-holes/",
            "review_status": "REVIEWED"
        }

        self.gravity = {
            "id": 1,
            "title": "Gravity",
            "category": "Physics",
            "domain": "Scientific advancement",
            "content": "Gravity describes gravitational interactions.",
            "keywords": "gravity mass attraction",
            "source": "https://www.nasa.gov/",
            "review_status": "REVIEWED"
        }

    def test_01_direct_subject(self):
        self.assertTrue(
            self.engine.subject_match(
                "What is gravity?", "Gravity"
            )
        )

    def test_02_related_subject(self):
        self.assertFalse(
            self.engine.subject_match(
                "What is gravity?", "Black Holes"
            )
        )

    def test_03_singular_plural(self):
        self.assertTrue(
            self.engine.subject_match(
                "What is a black hole?", "Black Holes"
            )
        )

    def test_04_case_insensitive(self):
        self.assertTrue(
            self.engine.subject_match(
                "What is GRAVITY?", "Gravity"
            )
        )

    def test_05_unrelated_subject(self):
        self.assertFalse(
            self.engine.subject_match(
                "What is calculus?", "Black Holes"
            )
        )

    def test_06_empty_subject(self):
        self.assertFalse(
            self.engine.subject_match("", "Gravity")
        )

    def test_07_partial_subject(self):
        self.assertFalse(
            self.engine.subject_match(
                "What is energy?", "Solar Energy"
            )
        )

    def test_08_multiple_words(self):
        self.assertTrue(
            self.engine.subject_match(
                "How does solar energy work?",
                "Solar Energy"
            )
        )

    def test_09_related_answer_excluded(self):
        self.library.search.return_value = [
            self.black_holes
        ]

        self.assertEqual(
            self.engine.search_library(
                "What is gravity?", 5
            ),
            []
        )

    def test_10_direct_answer_retained(self):
        self.library.search.return_value = [
            self.black_holes
        ]

        result = self.engine.search_library(
            "What is a black hole?", 5
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["title"], "Black Holes"
        )

    def test_11_direct_over_related(self):
        self.library.search.return_value = [
            self.black_holes, self.gravity
        ]

        result = self.engine.search_library(
            "What is gravity?", 5
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["title"], "Gravity"
        )

    def test_12_pending_excluded(self):
        pending = dict(
            self.gravity,
            review_status="PENDING_REVIEW"
        )

        self.library.search.return_value = [
            pending, self.black_holes
        ]

        self.assertEqual(
            self.engine.search_library(
                "What is gravity?", 5
            ),
            []
        )

    def test_13_rejected_excluded(self):
        self.library.search.return_value = [
            dict(self.gravity, review_status="REJECTED")
        ]

        self.assertEqual(
            self.engine.search_library("gravity", 5),
            []
        )

    def test_14_source_preserved(self):
        self.library.search.return_value = [
            self.gravity
        ]

        result = self.engine.search_library(
            "What is gravity?", 5
        )

        self.assertEqual(
            result[0]["source"],
            self.gravity["source"]
        )

    def test_15_verification_not_claimed(self):
        self.library.search.return_value = [
            self.gravity
        ]

        result = self.engine.search_library(
            "What is gravity?", 5
        )

        self.assertFalse(
            result[0]["independently_verified"]
        )

    def test_16_shutdown_preserved(self):
        self.ethics.is_shutdown.return_value = True

        result = self.engine.retrieve(
            "What is gravity?"
        )

        self.assertEqual(result["status"], "STOPPED")

    def test_17_privacy_preserved(self):
        self.ethics.detect_private_information.return_value = True

        result = self.engine.retrieve("private input")

        self.assertEqual(
            result["status"], "PRIVATE_INFORMATION"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
