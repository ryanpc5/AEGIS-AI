import unittest

from unittest.mock import MagicMock

from core.bridge_release import BridgeRelease
from core.pipeline_integrity import PipelineIntegrity


class BridgeReleaseTests(unittest.TestCase):

    def setUp(self):

        self.ethics = MagicMock()

        self.ethics.is_shutdown.return_value = False

        self.ethics.detect_private_information.return_value = False

        self.ethics.authorize.return_value = {
            "allowed": True
        }

        self.gate = BridgeRelease(
            ethics=self.ethics
        )

        self.question = "What is a black hole?"

        self.claim = (
            "A black hole is a region of spacetime."
        )

        self.report = {
            "status": "COMPLETED",
            "question": self.question,
            "answer": self.claim + " [1]",
            "pipeline_complete": True,
            "stages_completed": 5,
            "validation_passed": True,
            "response_release_allowed": True,
            "validation_checks_total": 17,
            "validation_checks_passed": 17,
            "validation_checks_failed": 0,
            "pipeline": [
                {
                    "stage": name,
                    "status": status,
                    "completed": True,
                    "processing_time_ms": 1.0
                }
                for name, status in
                PipelineIntegrity.EXPECTED_STAGES
            ],
            "validation_checks": {
                name: True
                for name in
                PipelineIntegrity.REQUIRED_CHECKS
            },
            "scientific_answer_available": True,
            "readiness":
                "PRIMARY_EVIDENCE_AVAILABLE",
            "uncertainty": "REVIEW_REQUIRED",
            "claims": [
                {
                    "claim_id": 1,
                    "text": self.claim,
                    "reference_numbers": [1],
                    "independently_verified": False
                }
            ],
            "references": [
                {
                    "number": 1,
                    "title": "Black Holes",
                    "url":
                        "https://science.nasa.gov/"
                        "universe/black-holes/",
                    "independently_verified": False
                }
            ],
            "claim_count": 1,
            "reference_count": 1,
            "independently_verified": False,
            "human_review_required": True,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def validate(self):

        return self.gate.validate(
            self.question,
            self.report
        )

    def assert_rejected(self, result, reason):

        self.assertEqual(
            result["status"], "WITHHELD"
        )

        self.assertEqual(
            result["reason"], reason
        )

        self.assertIs(result["allowed"], False)

        self.assertIs(
            result["response_release_allowed"],
            False
        )

        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

        self.assertNotIn("answer", result)

    def test_01_valid_scientific_report(self):

        result = self.validate()

        self.assertEqual(
            result["status"], "VALIDATED"
        )

        self.assertIs(result["allowed"], True)

        self.assertEqual(
            result["stages_verified"], 5
        )

        self.assertEqual(
            result["checks_verified"], 17
        )

    def test_02_insufficient_evidence(self):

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

        result = self.validate()

        self.assertIs(result["allowed"], True)

        self.assertIs(
            result["scientific_answer_available"],
            False
        )

    def test_03_question_mismatch(self):

        self.report["question"] = (
            "What is gravity?"
        )

        self.assert_rejected(
            self.validate(),
            "QUESTION_MISMATCH"
        )

    def test_04_missing_pipeline(self):

        self.report.pop("pipeline")

        self.assert_rejected(
            self.validate(),
            "PIPELINE_INTEGRITY_FAILED"
        )

    def test_05_failed_validation_record(self):

        name = PipelineIntegrity.REQUIRED_CHECKS[0]

        self.report["validation_checks"][name] = False

        self.assert_rejected(
            self.validate(),
            "PIPELINE_INTEGRITY_FAILED"
        )

    def test_06_claim_count_mismatch(self):

        self.report["claim_count"] = 99

        self.assert_rejected(
            self.validate(),
            "CLAIM_COUNT_MISMATCH"
        )

    def test_07_reference_count_mismatch(self):

        self.report["reference_count"] = 99

        self.assert_rejected(
            self.validate(),
            "REFERENCE_COUNT_MISMATCH"
        )

    def test_08_invalid_claim_reference(self):

        self.report["claims"][0][
            "reference_numbers"
        ] = [999]

        self.assert_rejected(
            self.validate(),
            "INVALID_CLAIM_REFERENCE"
        )

    def test_09_missing_scientific_support(self):

        self.report["claims"] = []
        self.report["claim_count"] = 0

        self.assert_rejected(
            self.validate(),
            "MISSING_SCIENTIFIC_SUPPORT"
        )

    def test_10_unsupported_scientific_content(self):

        self.report[
            "scientific_answer_available"
        ] = False

        self.assert_rejected(
            self.validate(),
            "UNSUPPORTED_SCIENTIFIC_CONTENT"
        )

    def test_11_emergency_shutdown(self):

        self.ethics.is_shutdown.return_value = True

        self.assert_rejected(
            self.validate(),
            "SYSTEM_SHUTDOWN"
        )

    def test_12_authorization_denied(self):

        self.ethics.authorize.return_value = {
            "allowed": False
        }

        self.assert_rejected(
            self.validate(),
            "AUTHORIZATION_DENIED"
        )

    def test_13_private_information(self):

        self.ethics.detect_private_information.return_value = True

        self.assert_rejected(
            self.validate(),
            "PRIVATE_INFORMATION"
        )

    def test_14_restricted_flags(self):

        for flag in BridgeRelease.RESTRICTED_FLAGS:

            with self.subTest(flag=flag):

                self.report[flag] = True

                self.assert_rejected(
                    self.validate(),
                    "RESTRICTED_FLAG_MISMATCH"
                )

                self.report[flag] = False

    def test_15_human_review_required(self):

        self.report["human_review_required"] = False

        self.assert_rejected(
            self.validate(),
            "HUMAN_REVIEW_REQUIRED"
        )


if __name__ == "__main__":

    unittest.main()
