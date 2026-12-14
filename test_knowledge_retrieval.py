import unittest
import tempfile
import math

from pathlib import Path
from unittest.mock import Mock

from core.ethics import EthicsEngine
from core.knowledge_retrieval import KnowledgeRetrieval
from core.retrieval_language import RetrievalLanguage


class TestKnowledgeRetrieval(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.ethics = EthicsEngine(
            Path(self.temp.name) / "safety.db"
        )

        self.library = Mock()
        self.memory = Mock()
        self.graph = Mock()
        self.conversation = Mock()

        self.entry = {
            "id": 1,
            "title": "Gravity",
            "category": "Physics",
            "domain": "Scientific advancement",
            "content": "Gravity attracts objects with mass.",
            "keywords": "gravity mass attraction",
            "source": "https://science.nasa.gov/",
            "review_status": "REVIEWED"
        }

        self.library.search.return_value = [
            self.entry
        ]

        self.memory.load.return_value = []
        self.graph.search.return_value = []
        self.graph.contradictions.return_value = []
        self.conversation.recall.return_value = []

        self.engine = KnowledgeRetrieval(
            library=self.library,
            memory=self.memory,
            graph=self.graph,
            conversation=self.conversation,
            ethics=self.ethics
        )

        self.original = {
            "status": "RESPONDED",
            "intent": "knowledge_question",
            "topic": "Scientific advancement",
            "response": "Insufficient stored knowledge."
        }

    def tearDown(self):

        self.temp.cleanup()

    def test_01_retrieval_status(self):

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["status"], "RETRIEVED"
        )

    def test_02_empty_query(self):

        result = self.engine.retrieve("")

        self.assertNotEqual(
            result["status"], "RETRIEVED"
        )

    def test_03_invalid_query_type(self):

        result = self.engine.retrieve(123)

        self.assertNotEqual(
            result["status"], "RETRIEVED"
        )

    def test_04_invalid_limit(self):

        result = self.engine.retrieve(
            "gravity", limit=100
        )

        self.assertNotEqual(
            result["status"], "RETRIEVED"
        )

    def test_05_private_information(self):

        result = self.engine.retrieve(
            "Email test@example.com"
        )

        self.assertNotEqual(
            result["status"], "RETRIEVED"
        )

    def test_06_reviewed_entry(self):

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            len(result["scientific_evidence"]), 1
        )

    def test_07_pending_entry(self):

        self.entry["review_status"] = "PENDING_REVIEW"

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["scientific_evidence"], []
        )

    def test_08_rejected_entry(self):

        self.entry["review_status"] = "REJECTED"

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["scientific_evidence"], []
        )

    def test_09_irrelevant_entry(self):

        result = self.engine.retrieve("zorbax")

        self.assertEqual(
            result["scientific_evidence"], []
        )

    def test_10_source_attribution(self):

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["scientific_evidence"][0]["source"],
            self.entry["source"]
        )

    def test_11_stored_observation(self):

        self.memory.load.return_value = [{
            "id": "observation-1",
            "topic": "Gravity",
            "information": "Gravity attracts mass.",
            "source": "operator",
            "confidence": 0.8
        }]

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            len(result["stored_observations"]), 1
        )

    def test_12_irrelevant_observation(self):

        self.memory.load.return_value = [{
            "id": "observation-2",
            "topic": "Plants",
            "information": "Plants need sunlight.",
            "source": "operator",
            "confidence": 0.8
        }]

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["stored_observations"], []
        )

    def graph_edge(self):

        return {
            "id": 1,
            "subject": "gravity",
            "relation": "related_to",
            "object": "mass",
            "source": "operator",
            "confidence": 0.8,
            "negative": False
        }

    def test_13_graph_relationship(self):

        self.graph.search.return_value = [
            self.graph_edge()
        ]

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            len(result["graph_relationships"]), 1
        )

    def test_14_negative_relationship(self):

        edge = self.graph_edge()
        edge["negative"] = True

        self.graph.search.return_value = [edge]

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["graph_relationships"], []
        )

    def test_15_disputed_relationship(self):

        self.graph.search.return_value = [
            self.graph_edge()
        ]

        self.graph.contradictions.return_value = [{
            "subject": "gravity",
            "relation": "related_to",
            "object": "mass",
            "status": "DISPUTED"
        }]

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["graph_relationships"], []
        )

    def test_16_personal_memory_separation(self):

        self.conversation.recall.return_value = [{
            "id": "memory-1",
            "category": "preference",
            "topic": "Gravity",
            "content": "I enjoy studying gravity."
        }]

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            len(result["personal_context"]), 1
        )

        self.assertFalse(
            result["personal_context"][0][
                "scientific_evidence"
            ]
        )

    def test_17_no_external_ai(self):

        result = self.engine.retrieve("gravity")

        self.assertFalse(
            result["external_ai_used"]
        )

    def test_18_no_network_access(self):

        result = self.engine.retrieve("gravity")

        self.assertFalse(
            result["network_access_performed"]
        )

    def test_19_no_automatic_training(self):

        result = self.engine.retrieve("gravity")

        self.assertFalse(
            result["automatic_training"]
        )

    def test_20_no_automatic_storage(self):

        result = self.engine.retrieve("gravity")

        self.assertFalse(
            result["automatic_storage"]
        )

    def test_21_emergency_shutdown(self):

        self.ethics.emergency_shutdown()

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["status"], "STOPPED"
        )

    def test_22_authorized_recovery(self):

        self.ethics.emergency_shutdown()
        self.ethics.operator_resume()

        result = self.engine.retrieve("gravity")

        self.assertEqual(
            result["status"], "RETRIEVED"
        )

    def test_23_plural_normalization(self):

        self.assertEqual(
            self.engine.normalize_word("objects"),
            "object"
        )

    def test_24_relevance_matching(self):

        result = self.engine.retrieve("gravity")

        score = result["scientific_evidence"][0][
            "relevance"
        ]

        self.assertEqual(score, 1.0)

    def test_25_invalid_confidence(self):

        value = self.engine.safe_confidence(
            float("nan")
        )

        self.assertTrue(math.isfinite(value))
        self.assertGreaterEqual(value, 0.0)
        self.assertLessEqual(value, 1.0)

    def test_26_reviewed_only_search(self):

        self.engine.retrieve("gravity")

        self.library.search.assert_called_with(
            "gravity",
            limit=30,
            reviewed_only=True
        )

    def test_27_verification_disclosure(self):

        result = self.engine.retrieve("gravity")

        self.assertFalse(
            result["independently_verified"]
        )

        self.assertFalse(
            result["scientific_evidence"][0][
                "independently_verified"
            ]
        )

    def test_28_language_integration(self):

        bridge = RetrievalLanguage(
            retrieval=self.engine,
            ethics=self.ethics
        )

        result = bridge.enhance(
            "What is gravity?",
            self.original
        )

        self.assertTrue(
            result["scientific_library_used"]
        )

        self.assertIn(
            "Gravity attracts objects",
            result["response"]
        )

        self.assertIn(
            self.entry["source"],
            result["response"]
        )

    def test_29_identity_preservation(self):

        bridge = RetrievalLanguage(
            retrieval=self.engine,
            ethics=self.ethics
        )

        identity = {
            "status": "RESPONDED",
            "intent": "identity",
            "response": "I am AEGIS AI."
        }

        result = bridge.enhance(
            "Who are you?", identity
        )

        self.assertEqual(result, identity)

    def test_30_language_shutdown(self):

        bridge = RetrievalLanguage(
            retrieval=self.engine,
            ethics=self.ethics
        )

        self.ethics.emergency_shutdown()

        result = bridge.enhance(
            "What is gravity?",
            self.original
        )

        self.assertEqual(
            result["status"], "STOPPED"
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
