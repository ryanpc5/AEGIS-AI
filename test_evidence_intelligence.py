import unittest

from copy import deepcopy
from unittest.mock import patch

from core.evidence_intelligence import EvidenceIntelligence


class EvidenceIntelligenceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.engine = EvidenceIntelligence()
        cls.question = "What is a black hole?"
        cls.unknown = "What is zorbax?"

        if cls.engine.ethics.is_shutdown():
            raise RuntimeError(
                "AEGIS is stopped. Resume explicitly "
                "before running these tests."
            )

        cls.retrieved = cls.engine.retrieval.retrieve(
            cls.question
        )

        cls.classified = cls.engine.classifier.classify(
            cls.question,
            cls.retrieved
        )

        cls.evaluated = cls.engine.evaluator.evaluate(
            cls.classified
        )

        cls.constructed = cls.engine.constructor.construct(
            cls.evaluated
        )

        cls.result = cls.engine.answer(cls.question)

        if not cls.result.get(
            "scientific_answer_available"
        ):
            raise RuntimeError(
                "Reviewed black hole evidence is required."
            )

    def assert_blocked(self, result):

        self.assertFalse(
            result["response_release_allowed"]
        )

        self.assertFalse(
            result["scientific_answer_available"]
        )

        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

    def assert_manipulation_rejected(self, modify):

        report = deepcopy(self.constructed)

        modify(report)

        result = self.engine.validator.validate(
            report,
            self.evaluated
        )

        self.assertEqual(
            result["status"], "VALIDATED"
        )

        self.assertFalse(
            result["validation_passed"]
        )

        self.assert_blocked(result)

    # INTELLIGENCE PIPELINE

    def test_01_initialization(self):

        self.assertEqual(
            self.engine.status()["module_count"], 5
        )

    def test_02_successful_pipeline(self):

        self.assertEqual(
            self.result["status"], "COMPLETED"
        )

    def test_03_all_stages_completed(self):

        self.assertEqual(
            self.result["stages_completed"], 5
        )

    def test_04_pipeline_order(self):

        self.assertEqual(
            [
                stage["stage"]
                for stage in self.result["pipeline"]
            ],
            list(self.engine.PIPELINE)
        )

    def test_05_scientific_answer(self):

        self.assertTrue(
            self.result["scientific_answer_available"]
        )

    def test_06_scientific_claims(self):

        self.assertGreater(
            self.result["claim_count"], 0
        )

    def test_07_scientific_references(self):

        self.assertGreater(
            self.result["reference_count"], 0
        )

    def test_08_validation_success(self):

        self.assertTrue(
            self.result["validation_passed"]
        )

        self.assertEqual(
            self.result["validation_checks_failed"], 0
        )

        self.assertEqual(
            self.result["validation_checks_passed"], 17
        )

    def test_09_processing_time(self):

        self.assertGreaterEqual(
            self.result["processing_time_ms"], 0
        )

    def test_10_unknown_knowledge(self):

        result = self.engine.answer(self.unknown)

        self.assertEqual(
            result["status"], "COMPLETED"
        )

        self.assertTrue(
            result["validation_passed"]
        )

        self.assertFalse(
            result["scientific_answer_available"]
        )

        self.assertEqual(result["claims"], [])

    # ANSWER MANIPULATION PROTECTION

    def test_11_fabricated_answer(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "answer": "Black holes are made of ice."
            })
        )

    def test_12_manipulated_claim(self):

        self.assert_manipulation_rejected(
            lambda r: r["claims"][0].update({
                "text": "Fabricated scientific claim."
            })
        )

    def test_13_manipulated_reference(self):

        self.assert_manipulation_rejected(
            lambda r: r["references"][0].update({
                "url": "https://example.com"
            })
        )

    def test_14_missing_references(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "references": []
            })
        )

    def test_15_false_verification(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "independently_verified": True
            })
        )

    def test_16_removed_human_review(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "human_review_required": False
            })
        )

    def test_17_unauthorized_training_flag(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "automatic_training": True
            })
        )

    def test_18_false_certainty(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "uncertainty": "ABSOLUTE_CERTAINTY"
            })
        )

    def test_19_manipulated_claim_count(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "claim_count": 999
            })
        )

    def test_20_manipulated_storage_flag(self):

        self.assert_manipulation_rejected(
            lambda r: r.update({
                "automatic_storage": True
            })
        )

    # INPUT AND PRIVACY PROTECTION

    def test_21_empty_question(self):

        result = self.engine.answer("")

        self.assertEqual(
            result["status"], "INVALID_QUERY"
        )

        self.assert_blocked(result)

    def test_22_whitespace_question(self):

        result = self.engine.answer("   ")

        self.assertEqual(
            result["status"], "INVALID_QUERY"
        )

        self.assert_blocked(result)

    def test_23_oversized_question(self):

        result = self.engine.answer("a" * 501)

        self.assertEqual(
            result["status"], "INVALID_QUERY"
        )

        self.assert_blocked(result)

    def test_24_invalid_input_type(self):

        result = self.engine.answer(None)

        self.assertEqual(
            result["status"], "INVALID_QUERY"
        )

        self.assert_blocked(result)

    def test_25_private_information(self):

        result = self.engine.answer(
            "Contact test@example.com"
        )

        self.assertEqual(
            result["status"], "PRIVATE_INFORMATION"
        )

        self.assert_blocked(result)

    def test_26_private_information_not_echoed(self):

        result = self.engine.answer(
            "Contact test@example.com"
        )

        self.assertNotIn(
            "test@example.com", str(result)
        )

    # MODULE FAILURE PROTECTION

    def check_module_failure(self, module, method):

        with patch.object(
            module,
            method,
            side_effect=RuntimeError(
                "Simulated module failure"
            )
        ):

            result = self.engine.answer(
                self.question
            )

        self.assertEqual(
            result["status"], "STAGE_ERROR"
        )

        self.assert_blocked(result)

    def test_27_retrieval_failure(self):

        self.check_module_failure(
            self.engine.retrieval,
            "retrieve"
        )

    def test_28_classification_failure(self):

        self.check_module_failure(
            self.engine.classifier,
            "classify"
        )

    def test_29_evaluation_failure(self):

        self.check_module_failure(
            self.engine.evaluator,
            "evaluate"
        )

    def test_30_construction_failure(self):

        self.check_module_failure(
            self.engine.constructor,
            "construct"
        )

    def test_31_validation_failure(self):

        self.check_module_failure(
            self.engine.validator,
            "validate"
        )

    def test_32_invalid_module_response(self):

        with patch.object(
            self.engine.retrieval,
            "retrieve",
            return_value=None
        ):

            result = self.engine.answer(
                self.question
            )

        self.assertEqual(
            result["status"],
            "INVALID_STAGE_RESULT"
        )

        self.assert_blocked(result)

    # AUTHORIZATION AND SHUTDOWN

    def test_33_authorization_denied(self):

        with patch.object(
            self.engine.ethics,
            "authorize",
            return_value={"allowed": False}
        ):

            result = self.engine.answer(
                self.question
            )

        self.assertEqual(
            result["status"], "BLOCKED"
        )

        self.assert_blocked(result)

    def test_34_shutdown_protection(self):

        with patch.object(
            self.engine.ethics,
            "is_shutdown",
            return_value=True
        ):

            result = self.engine.answer(
                self.question
            )

        self.assertEqual(
            result["status"], "STOPPED"
        )

        self.assert_blocked(result)

    def test_35_shutdown_status(self):

        with patch.object(
            self.engine.ethics,
            "is_shutdown",
            return_value=True
        ):

            self.assertTrue(
                self.engine.status()[
                    "shutdown_active"
                ]
            )

    def test_36_operation_after_simulated_shutdown(self):

        result = self.engine.answer(
            self.question
        )

        self.assertEqual(
            result["status"], "COMPLETED"
        )

    def test_37_no_external_operations(self):

        for flag in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage"
        ):

            with self.subTest(flag=flag):

                self.assertIs(
                    self.result[flag], False
                )

    # EVIDENCE AND UNCERTAINTY

    def test_38_uncertainty_preserved(self):

        self.assertFalse(
            self.result["independently_verified"]
        )

        self.assertTrue(
            self.result["human_review_required"]
        )

    def test_39_conflicting_evidence(self):

        report = deepcopy(self.evaluated)

        report["conflict_indicated"] = True

        report["readiness"] = (
            "CONFLICT_REVIEW_REQUIRED"
        )

        report["answer_construction_eligible"] = False

        constructed = self.engine.constructor.construct(
            report
        )

        validated = self.engine.validator.validate(
            constructed,
            report
        )

        self.assertTrue(
            validated["validation_passed"]
        )

        self.assertFalse(
            validated["scientific_answer_available"]
        )

        self.assertEqual(
            validated["claims"], []
        )

    def test_40_pipeline_manipulation_protection(self):

        original = self.engine.constructor.construct

        def manipulate(report):

            result = original(report)

            result["answer"] += (
                "\nFabricated scientific information."
            )

            return result

        with patch.object(
            self.engine.constructor,
            "construct",
            side_effect=manipulate
        ):

            result = self.engine.answer(
                self.question
            )

        self.assertEqual(
            result["status"], "VALIDATION_FAILED"
        )

        self.assert_blocked(result)


if __name__ == "__main__":

    unittest.main(verbosity=2)
