import unittest

from copy import deepcopy
from unittest.mock import MagicMock

from core.evidence_bridge import EvidenceBridge
from test_bridge_release import BridgeReleaseTests


class BridgeActivationTests(unittest.TestCase):

    def setUp(self):

        fixture = BridgeReleaseTests()
        fixture.setUp()

        self.ethics = fixture.ethics
        self.question = fixture.question
        self.report = deepcopy(fixture.report)

        self.engine = MagicMock()
        self.engine.answer.return_value = self.report

        self.bridge = EvidenceBridge(
            engine=self.engine,
            ethics=self.ethics
        )

        self.original = {
            "status": "RESPONDED",
            "intent": "greeting",
            "response": "Untrusted upstream answer.",
            "topic": "Astronomy",
            "context_used": True,
            "analysis": {"ambiguous": True}
        }

    def run_bridge(self, message=None):

        return self.bridge.enhance(
            self.question if message is None
            else message,
            self.original
        )

    def assert_blocked(self, result):

        self.assertIs(
            result["response_release_allowed"],
            False
        )

        self.assertIs(
            result["scientific_answer_available"],
            False
        )

        self.assertNotIn(
            "evidence_intelligence", result
        )

        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

    def test_01_scientific_routing(self):

        result = self.run_bridge()

        self.assertEqual(
            result["communication_path"],
            "SCIENTIFIC"
        )

        self.assertIs(
            result["bridge_release_validated"],
            True
        )

        self.engine.answer.assert_called_once_with(
            self.question
        )

    def test_02_protected_intent_override(self):

        for intent in (
            "greeting",
            "identity",
            "mission",
            "system_status",
            "farewell",
            "research_request",
            "follow_up"
        ):

            with self.subTest(intent=intent):

                self.original["intent"] = intent
                result = self.run_bridge()

                self.assertEqual(
                    result["communication_path"],
                    "SCIENTIFIC"
                )

    def test_03_general_reply(self):

        result = self.run_bridge("Hello.")

        self.assertEqual(
            result["routing_decision"],
            "GENERAL"
        )

        self.assertNotEqual(
            result["response"],
            self.original["response"]
        )

        self.engine.answer.assert_not_called()

    def test_04_identity_reply(self):

        result = self.run_bridge("Who are you?")

        self.assertIn(
            "AEGIS AI", result["response"]
        )

        self.engine.answer.assert_not_called()

    def test_05_personal_route(self):

        result = self.run_bridge("Show my memories.")

        self.assertEqual(
            result["routing_decision"],
            "PERSONAL"
        )

        self.engine.answer.assert_not_called()

    def test_06_research_route(self):

        result = self.run_bridge(
            "Research solar energy."
        )

        self.assertEqual(
            result["routing_decision"],
            "RESEARCH"
        )

        self.engine.answer.assert_not_called()

    def test_07_unresolved_follow_up(self):

        result = self.run_bridge(
            "How does it form?"
        )

        self.assertEqual(
            result["routing_decision"],
            "CLARIFICATION"
        )

        self.engine.answer.assert_not_called()

    def test_08_unicode_protection(self):

        result = self.run_bridge("Hello \u200b")

        self.assertEqual(
            result["routing_decision"],
            "CLARIFICATION"
        )

        self.engine.answer.assert_not_called()

    def test_09_invalid_upstream_report(self):

        self.original = None

        self.assert_blocked(self.run_bridge())

        self.engine.answer.assert_not_called()

    def test_10_question_mismatch(self):

        self.report["question"] = "What is gravity?"

        self.assert_blocked(self.run_bridge())

    def test_11_missing_pipeline(self):

        self.report.pop("pipeline")

        self.assert_blocked(self.run_bridge())

    def test_12_claim_count_mismatch(self):

        self.report["claim_count"] = 99

        self.assert_blocked(self.run_bridge())

    def test_13_invalid_reference(self):

        self.report["claims"][0][
            "reference_numbers"
        ] = [999]

        self.assert_blocked(self.run_bridge())

    def test_14_restricted_flag(self):

        self.report["external_ai_used"] = True

        self.assert_blocked(self.run_bridge())

    def test_15_human_review_removed(self):

        self.report["human_review_required"] = False

        self.assert_blocked(self.run_bridge())

    def test_16_shutdown(self):

        self.ethics.is_shutdown.return_value = True

        self.assert_blocked(self.run_bridge())

        self.engine.answer.assert_not_called()

    def test_17_authorization_denied(self):

        self.ethics.authorize.return_value = {
            "allowed": False
        }

        self.assert_blocked(self.run_bridge())

        self.engine.answer.assert_not_called()

    def test_18_private_information(self):

        self.ethics.detect_private_information.return_value = True

        self.assert_blocked(self.run_bridge())

        self.engine.answer.assert_not_called()

    def test_19_engine_exception(self):

        self.engine.answer.side_effect = (
            RuntimeError("Simulated failure")
        )

        self.assert_blocked(self.run_bridge())

    def test_20_insufficient_evidence(self):

        self.report.update({
            "answer":
                "Insufficient reviewed evidence.",
            "scientific_answer_available": False,
            "readiness": "INSUFFICIENT_EVIDENCE",
            "claims": [],
            "references": [],
            "claim_count": 0,
            "reference_count": 0
        })

        result = self.run_bridge()

        self.assertEqual(
            result["status"], "RESPONDED"
        )

        self.assertIs(
            result["bridge_release_validated"],
            True
        )

        self.assertIs(
            result["scientific_answer_available"],
            False
        )

        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])


if __name__ == "__main__":
    unittest.main()
