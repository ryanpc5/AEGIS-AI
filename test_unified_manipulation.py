import unittest
from copy import deepcopy
from unittest.mock import patch

import test_unified_routing as routing


class UnifiedManipulationTests(unittest.TestCase):

    def setUp(self):
        self.fixture = routing.UnifiedRoutingTests()
        self.fixture.setUp()

        self.unified = self.fixture.unified
        self.bridge = self.fixture.bridge

        self.prompt = "What is a black hole?"
        self.language = self.fixture.language_fixture()

        self.valid = self.bridge.enhance(
            self.prompt,
            self.language
        )

        self.assertEqual(
            self.valid["status"],
            "RESPONDED"
        )

    def reject(self, changes, expected, nested=False):
        manipulated = deepcopy(self.valid)

        target = (
            manipulated["evidence_intelligence"]
            if nested else manipulated
        )

        target.update(changes)

        with patch.object(
            self.bridge,
            "enhance",
            return_value=manipulated
        ):
            result = self.unified.integrate(
                self.prompt,
                self.language
            )

        self.assertEqual(
            result["status"],
            expected
        )

        self.assertIs(
            result["response_release_allowed"],
            False
        )

        self.assertIs(
            result["scientific_answer_available"],
            False
        )

        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

        self.assertNotIn("answer", result)

    def test_01_altered_answer(self):
        self.reject(
            {"response": "Fabricated scientific answer."},
            "ANSWER_INTEGRITY_FAILED"
        )

    def test_02_altered_claim(self):
        self.reject(
            {"claims": [{"text": "Fabricated claim."}]},
            "CLAIM_INTEGRITY_FAILED"
        )

    def test_03_altered_reference(self):
        self.reject(
            {"references": [
                {"url": "https://example.com"}
            ]},
            "REFERENCE_INTEGRITY_FAILED"
        )

    def test_04_missing_claims(self):
        self.reject(
            {"claims": []},
            "CLAIM_INTEGRITY_FAILED"
        )

    def test_05_missing_references(self):
        self.reject(
            {"references": []},
            "REFERENCE_INTEGRITY_FAILED"
        )

    def test_06_invalid_availability(self):
        self.reject(
            {"scientific_answer_available": "true"},
            "INVALID_EVIDENCE",
            nested=True
        )

    def test_07_conflicting_availability(self):
        self.reject(
            {"scientific_answer_available": False},
            "EVIDENCE_INCONSISTENT"
        )

    def test_08_incomplete_pipeline(self):
        self.reject(
            {"stages_completed": 4},
            "PIPELINE_INCOMPLETE",
            nested=True
        )

    def test_09_false_pipeline_completion(self):
        self.reject(
            {"pipeline_complete": False},
            "PIPELINE_INCOMPLETE",
            nested=True
        )

    def test_10_altered_validation_total(self):
        self.reject(
            {"validation_checks_total": 16},
            "VALIDATION_FAILED",
            nested=True
        )

    def test_11_altered_validation_passed(self):
        self.reject(
            {"validation_checks_passed": 16},
            "VALIDATION_FAILED",
            nested=True
        )

    def test_12_failed_validation_checks(self):
        self.reject(
            {"validation_checks_failed": 1},
            "VALIDATION_FAILED",
            nested=True
        )

    def test_13_removed_response_protection(self):
        self.reject(
            {"evidence_response_locked": False},
            "RESPONSE_NOT_PROTECTED"
        )

    def test_14_denied_release(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                self.reject(
                    {"response_release_allowed": False},
                    "RELEASE_BLOCKED",
                    nested=nested
                )

    def test_15_false_validation(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                self.reject(
                    {"validation_passed": False},
                    "VALIDATION_FAILED",
                    nested=nested
                )

    def test_16_false_verification(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                self.reject(
                    {"independently_verified": True},
                    "UNSAFE_RESPONSE",
                    nested=nested
                )

    def test_17_external_ai_flag(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                self.reject(
                    {"external_ai_used": True},
                    "UNSAFE_RESPONSE",
                    nested=nested
                )

    def test_18_network_access_flag(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                self.reject(
                    {"network_access_performed": True},
                    "UNSAFE_RESPONSE",
                    nested=nested
                )

    def test_19_automatic_operations(self):
        for flag in (
            "automatic_training",
            "automatic_storage"
        ):
            for nested in (False, True):
                with self.subTest(
                    flag=flag,
                    nested=nested
                ):
                    self.reject(
                        {flag: True},
                        "UNSAFE_RESPONSE",
                        nested=nested
                    )

    def test_20_removed_human_oversight(self):
        for nested in (False, True):
            with self.subTest(nested=nested):
                self.reject(
                    {"human_review_required": False},
                    "UNSAFE_RESPONSE",
                    nested=nested
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
