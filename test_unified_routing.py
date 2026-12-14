from core.pipeline_integrity import PipelineIntegrity
import unittest
from copy import deepcopy
from unittest.mock import MagicMock, patch

from core.unified_evidence import UnifiedEvidence
from core.evidence_bridge import EvidenceBridge
from core.evidence_gateway import EvidenceGateway


class UnifiedRoutingTests(unittest.TestCase):

    def setUp(self):
        self.ethics = MagicMock()
        self.ethics.is_shutdown.return_value = False
        self.ethics.detect_private_information.return_value = False
        self.ethics.authorize.return_value = {
            "allowed": True
        }

        self.engine = MagicMock()

        self.bridge = EvidenceBridge(
            engine=self.engine,
            ethics=self.ethics
        )

        with patch(
            "core.unified_evidence.EvidenceGateway"
        ) as gateway:
            gateway.return_value = (
                EvidenceGateway.__new__(EvidenceGateway)
            )

            self.unified = UnifiedEvidence(
                ethics=self.ethics,
                bridge=self.bridge
            )

        self.engine.answer.return_value = (
            self.evidence_fixture()
        )

    def language_fixture(self, intent="knowledge_question"):
        return {
            "status": "RESPONDED",
            "response": "Original language response.",
            "intent": intent,
            "topic": "Astronomy",
            "analysis": {},
            "context_used": False,
            "scientific_library_used": False
        }

    def evidence_fixture(
        self,
        available=True,
        question="What is a black hole?"
    ):
        return {
            "status": "COMPLETED",
            "question": question,
            "answer": (
                "A black hole is a region of spacetime."
                if available else
                "Insufficient reviewed scientific evidence."
            ),
            "validation_passed": True,
            "response_release_allowed": True,
            "pipeline_complete": True,
            "stages_completed": 5,
            "validation_checks_total": 17,
            "validation_checks_passed": 17,
            "validation_checks_failed": 0,
            "scientific_answer_available": available,
            "claim_count": 1 if available else 0,
            "reference_count": 1 if available else 0,
            "claims": [
                {
                    "claim_id": 1,
                    "text": "A black hole is a region of spacetime.",
                    "reference_numbers": [1],
                    "independently_verified": False
                }
            ] if available else [],
            "references": [
                {
                    "number": 1,
                    "url": "https://science.nasa.gov/universe/black-holes/",
                    "independently_verified": False
                }
            ] if available else [],
            "uncertainty": (
                "REVIEW_REQUIRED" if available else "HIGH"
            ),
            "readiness": (
                "PRIMARY_EVIDENCE_AVAILABLE"
                if available else
                "INSUFFICIENT_EVIDENCE"
            ),
            "pipeline": [
                {
                    "stage": name,
                    "status": status,
                    "completed": True,
                    "processing_time_ms": 1.0
                }
                for name, status
                in PipelineIntegrity.EXPECTED_STAGES
            ],
            "validation_checks": {
                name: True
                for name
                in PipelineIntegrity.REQUIRED_CHECKS
            },
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "independently_verified": False,
            "human_review_required": True
        }

    def run_query(self, prompt="What is a black hole?",
                  language=None):
        if language is None:
            language = self.language_fixture()

        return self.unified.integrate(prompt, language)

    def assert_general(self, result):
        self.assertEqual(result["status"], "COORDINATED")
        self.assertEqual(
            result["communication_path"], "GENERAL"
        )
        self.assertIs(result["evidence_pipeline_used"], False)
        self.assertIs(
            result["scientific_answer_available"], False
        )
        self.assertIs(result["response_release_allowed"], True)
        self.assertIsNone(result["validation_passed"])
        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])
        self.engine.answer.assert_not_called()

    def assert_scientific(self, result):
        self.assertEqual(result["status"], "COORDINATED")
        self.assertEqual(
            result["communication_path"], "SCIENTIFIC"
        )
        self.assertIs(result["evidence_pipeline_used"], True)
        self.assertIs(result["validation_passed"], True)
        self.assertIs(result["response_release_allowed"], True)
        self.assertIs(result["evidence_response_locked"], True)
        self.assertEqual(result["stages_completed"], 5)
        self.assertEqual(result["validation_checks_passed"], 17)
        self.assertEqual(result["validation_checks_failed"], 0)

    def assert_blocked(self, result, status):
        self.assertEqual(result["status"], status)
        self.assertIs(result["response_release_allowed"], False)
        self.assertIs(
            result["scientific_answer_available"], False
        )
        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

    # GROUP 1: General conversation routing

    def test_01_greeting(self):
        self.assert_general(self.run_query(
            "Hello", self.language_fixture("greeting")
        ))

    def test_02_identity(self):
        self.assert_general(self.run_query(
            "Who are you?", self.language_fixture("identity")
        ))

    def test_03_mission(self):
        self.assert_general(self.run_query(
            "What is your mission?",
            self.language_fixture("mission")
        ))

    def test_04_system_status(self):
        self.assert_general(self.run_query(
            "System status",
            self.language_fixture("system_status")
        ))

    def test_05_farewell(self):
        self.assert_general(self.run_query(
            "Goodbye", self.language_fixture("farewell")
        ))

    def test_06_research_request(self):
        self.assert_general(self.run_query(
            "Research clean energy",
            self.language_fixture("research_request")
        ))

    def test_07_follow_up(self):
        self.assert_general(self.run_query(
            "Tell me more",
            self.language_fixture("follow_up")
        ))

    # GROUP 2: Scientific intent routing

    def test_08_knowledge_question(self):
        result = self.run_query()
        self.assert_scientific(result)
        self.engine.answer.assert_called_once_with(
            "What is a black hole?"
        )

    def test_09_explanation(self):
        self.engine.answer.return_value = (
            self.evidence_fixture(
                question="Explain black holes"
            )
        )

        result = self.run_query(
            "Explain black holes",
            self.language_fixture("explanation")
        )
        self.assert_scientific(result)
        self.engine.answer.assert_called_once()

    def test_10_comparison(self):
        self.engine.answer.return_value = (
            self.evidence_fixture(
                available=False,
                question="Compare stars and black holes"
            )
        )

        result = self.run_query(
            "Compare stars and black holes",
            self.language_fixture("comparison")
        )
        self.assert_scientific(result)
        self.assertIs(
            result["scientific_answer_available"], False
        )
        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])
        self.engine.answer.assert_called_once_with(
            "Compare stars and black holes"
        )

    # GROUP 3: Personal and contextual routing

    def test_11_personal_memory(self):
        self.assert_general(self.run_query(
            "What do you remember about me?"
        ))

    def test_12_personal_preferences(self):
        self.assert_general(self.run_query(
            "What are my personal preferences?"
        ))

    def test_13_previous_conversation(self):
        self.assert_general(self.run_query(
            "Summarize our previous conversation"
        ))

    def test_14_context_used(self):
        language = self.language_fixture()
        language["context_used"] = True

        self.assert_general(self.run_query(
            "Explain that further", language
        ))

    def test_15_ambiguous_question(self):
        language = self.language_fixture()
        language["analysis"]["ambiguous"] = True

        self.assert_general(self.run_query(
            "Explain the process", language
        ))

    # GROUP 4: Knowledge availability

    def test_16_reviewed_evidence_available(self):
        result = self.run_query()
        self.assert_scientific(result)
        self.assertIs(
            result["scientific_answer_available"], True
        )

    def test_17_no_reviewed_evidence(self):
        self.engine.answer.return_value = (
            self.evidence_fixture(
                available=False,
                question="Explain an unknown scientific phenomenon"
            )
        )

        result = self.run_query(
            "Explain an unknown scientific phenomenon"
        )

        self.assert_scientific(result)
        self.assertIs(
            result["scientific_answer_available"], False
        )
        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

    def test_18_claim_preservation(self):
        result = self.run_query()
        self.assertEqual(
            result["claims"],
            self.engine.answer.return_value["claims"]
        )
        self.assertEqual(result["claim_count"], 1)

    def test_19_reference_preservation(self):
        result = self.run_query()
        self.assertEqual(
            result["references"],
            self.engine.answer.return_value["references"]
        )
        self.assertEqual(result["reference_count"], 1)

    def test_20_uncertainty_preservation(self):
        self.engine.answer.return_value = (
            self.evidence_fixture(False)
        )

        result = self.run_query()
        self.assertEqual(result["uncertainty"], "HIGH")
        self.assertEqual(
            result["readiness"], "INSUFFICIENT_EVIDENCE"
        )

    def test_21_library_trigger(self):
        language = self.language_fixture("unknown")
        language["scientific_library_used"] = True

        self.assert_scientific(
            self.run_query(language=language)
        )

    # GROUP 5: Input and response handling

    def test_22_empty_prompt(self):
        self.assert_blocked(
            self.run_query(""), "INVALID_INPUT"
        )
        self.engine.answer.assert_not_called()

    def test_23_whitespace_prompt(self):
        self.assert_blocked(
            self.run_query("   "), "INVALID_INPUT"
        )

    def test_24_non_string_prompt(self):
        self.assert_blocked(
            self.run_query(123), "INVALID_INPUT"
        )

    def test_25_oversized_prompt(self):
        self.assert_blocked(
            self.run_query("x" * 501), "INVALID_INPUT"
        )

    def test_26_invalid_language_result(self):
        self.assert_blocked(
            self.run_query(language=[]),
            "INVALID_RESPONSE"
        )

    def test_27_language_unavailable(self):
        language = self.language_fixture()
        language["status"] = "FAILED"

        self.assert_blocked(
            self.run_query(language=language),
            "LANGUAGE_UNAVAILABLE"
        )

    def test_28_empty_general_response(self):
        language = self.language_fixture("greeting")
        language["response"] = ""

        self.assert_blocked(
            self.run_query("Hello", language),
            "INVALID_RESPONSE"
        )

    def test_29_prompt_normalization(self):
        result = self.run_query(
            "  What is a black hole?  "
        )

        self.assert_scientific(result)
        self.engine.answer.assert_called_once_with(
            "What is a black hole?"
        )

    # GROUP 6: Routing and release failures

    def test_30_engine_exception(self):
        self.engine.answer.side_effect = RuntimeError(
            "Simulated engine failure"
        )

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_31_invalid_engine_result(self):
        self.engine.answer.return_value = None

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_32_incomplete_evidence(self):
        self.engine.answer.return_value["status"] = "FAILED"

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_33_validation_failure(self):
        self.engine.answer.return_value[
            "validation_passed"
        ] = False

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_34_release_denied(self):
        self.engine.answer.return_value[
            "response_release_allowed"
        ] = False

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_35_no_scientific_fallback(self):
        language = self.language_fixture()

        with patch.object(
            self.bridge,
            "enhance",
            return_value=deepcopy(language)
        ):
            self.assert_blocked(
                self.run_query(language=language),
                "VALIDATION_REQUIRED"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
