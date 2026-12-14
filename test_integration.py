import unittest
from unittest.mock import MagicMock

from core.integration import IntelligenceIntegration


class IntegrationTests(unittest.TestCase):

    def setUp(self):
        self.aegis = IntelligenceIntegration.__new__(
            IntelligenceIntegration
        )

        self.aegis.ethics = MagicMock()
        self.aegis.neural = MagicMock()
        self.aegis.language = MagicMock()
        self.aegis.graph = MagicMock()
        self.aegis.reasoning = MagicMock()
        self.aegis.problem_solver = MagicMock()

        self.aegis.unified_evidence = MagicMock()

        self.aegis.unified_evidence.integrate.return_value = {
            "status": "COORDINATED",
            "communication_path": "GENERAL",
            "answer": "Clean energy reduces pollution.",
            "response_release_allowed": True,
            "scientific_answer_available": False,
            "evidence_pipeline_used": False,
            "validation_passed": None,
            "claims": [],
            "references": [],
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True
        }

        self.aegis.ethics.is_shutdown.return_value = False

        self.aegis.ethics.detect_private_information\
            .return_value = False

        self.aegis.ethics.authorize.return_value = {
            "allowed": True,
            "status": "ALLOWED"
        }

        self.aegis.neural.generate.return_value = {
            "status": "GENERATED",
            "text": "Solar energy uses sunlight.",
            "verified": False
        }

        self.aegis.language.respond.return_value = {
            "status": "RESPONDED",
            "response": "Clean energy reduces pollution.",
            "topic": "Clean energy",
            "recalled_memories": [
                {"content": "Solar energy research"}
            ]
        }

        self.aegis.reasoning.think.return_value = {
            "observations": 2,
            "conclusions": [
                {"claim": "Solar energy is renewable"}
            ],
            "contradictions": [],
            "hypotheses": []
        }

        self.edge = {
            "subject": "solar energy",
            "relation": "is_a",
            "object": "renewable energy",
            "negative": False
        }

        self.aegis.graph.search.return_value = [
            self.edge
        ]

        self.aegis.graph.contradictions.return_value = []

        self.aegis.graph.claim_key.side_effect = (
            lambda edge: (
                edge["subject"],
                edge["relation"],
                edge["object"]
            )
        )

        self.aegis.problem_solver.solve.return_value = {
            "status": "ANALYZED",
            "human_review_required": True
        }

    def response(self, **kwargs):
        return self.aegis.respond(
            "Explain clean energy",
            **kwargs
        )

    def test_01_successful_integration(self):
        self.assertEqual(
            self.response()["status"],
            "INTEGRATED"
        )

    def test_02_shutdown_blocks_response(self):
        self.aegis.ethics.is_shutdown.return_value = True

        self.assertEqual(
            self.response()["status"],
            "STOPPED"
        )

        self.aegis.neural.generate.assert_not_called()

    def test_03_private_information_blocked(self):
        self.aegis.ethics.detect_private_information\
            .return_value = True

        self.assertEqual(
            self.response()["status"],
            "PRIVATE_INFORMATION"
        )

        self.aegis.neural.generate.assert_not_called()

    def test_04_empty_prompt_rejected(self):
        with self.assertRaises(ValueError):
            self.aegis.respond("")

    def test_05_long_prompt_rejected(self):
        with self.assertRaises(ValueError):
            self.aegis.respond("a" * 501)

    def test_06_invalid_problem_setting(self):
        with self.assertRaises(ValueError):
            self.response(
                include_problem_solving="yes"
            )

    def test_07_neural_generation_used(self):
        result = self.response()

        self.assertEqual(
            result["neural_generation"]["text"],
            "Solar energy uses sunlight."
        )

        self.aegis.neural.generate.assert_called_once()

    def test_08_language_intelligence_used(self):
        result = self.response()

        self.assertEqual(
            result["language_response"],
            "Clean energy reduces pollution."
        )

    def test_09_conversational_memory_used(self):
        result = self.response()

        self.assertEqual(
            len(result["conversational_memories"]),
            1
        )

    def test_10_symbolic_reasoning_used(self):
        result = self.response()

        self.assertEqual(
            result["symbolic_reasoning"]["observations"],
            2
        )

    def test_11_knowledge_graph_used(self):
        result = self.response()

        self.assertEqual(
            len(result["knowledge_graph"]),
            1
        )

    def test_12_problem_solving_disabled(self):
        result = self.response()

        self.assertIsNone(
            result["problem_solving"]
        )

        self.aegis.problem_solver.solve\
            .assert_not_called()

    def test_13_problem_solving_enabled(self):
        result = self.response(
            include_problem_solving=True
        )

        self.assertEqual(
            result["problem_solving"]["status"],
            "ANALYZED"
        )

        self.aegis.problem_solver.solve\
            .assert_called_once()

    def test_14_no_external_ai(self):
        self.assertFalse(
            self.response()["integration"][
                "external_ai_used"
            ]
        )

    def test_15_no_network_access(self):
        self.assertFalse(
            self.response()["integration"][
                "network_access_performed"
            ]
        )

    def test_16_no_automatic_training(self):
        self.assertFalse(
            self.response()["integration"][
                "automatic_training"
            ]
        )

    def test_17_human_review_required(self):
        result = self.response()["integration"]

        self.assertTrue(
            result["human_review_required"]
        )

        self.assertFalse(
            result["automatic_execution"]
        )

        self.assertFalse(
            result["independently_verified"]
        )

    def test_18_denied_permission(self):
        self.aegis.ethics.authorize.return_value = {
            "allowed": False,
            "status": "BLOCKED"
        }

        self.assertEqual(
            self.response()["status"],
            "BLOCKED"
        )

        self.aegis.neural.generate.assert_not_called()

    def test_19_neural_failure_handled(self):
        self.aegis.neural.generate.return_value = {
            "status": "ERROR"
        }

        self.assertEqual(
            self.response()["status"],
            "ERROR"
        )

        self.aegis.language.respond.assert_not_called()

    def test_20_disputed_graph_claim_excluded(self):
        self.aegis.graph.contradictions.return_value = [
            {
                "subject": "solar energy",
                "relation": "is_a",
                "object": "renewable energy"
            }
        ]

        result = self.response()

        self.assertEqual(
            result["knowledge_graph"],
            []
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
