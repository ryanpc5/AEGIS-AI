import unittest

from core.pipeline_integrity import PipelineIntegrity


class PipelineIntegrityTests(unittest.TestCase):

    def setUp(self):

        self.security = PipelineIntegrity()

    def fixture(self):

        stages = [
            ("knowledge_retrieval", "RETRIEVED"),
            ("evidence_classification", "CLASSIFIED"),
            ("evidence_evaluation", "EVALUATED"),
            ("answer_construction", "CONSTRUCTED"),
            ("answer_validation", "VALIDATED")
        ]

        checks = (
            "query_consistency",
            "claim_count_consistency",
            "reference_count_consistency",
            "claim_evidence_consistency",
            "reference_integrity",
            "answer_text_integrity",
            "readiness_consistency",
            "scientific_availability_consistency",
            "uncertainty_preserved",
            "verification_status_preserved",
            "human_review_preserved",
            "external_ai_disabled",
            "network_access_disabled",
            "automatic_training_disabled",
            "automatic_storage_disabled",
            "conflict_protection",
            "complete_report_integrity"
        )

        return {
            "status": "COMPLETED",
            "pipeline_complete": True,
            "validation_passed": True,
            "response_release_allowed": True,
            "pipeline": [
                {
                    "stage": name,
                    "status": status,
                    "completed": True,
                    "processing_time_ms": 1.0
                }
                for name, status in stages
            ],
            "validation_checks": {
                name: True for name in checks
            },
            "stages_completed": 5,
            "validation_checks_total": 17,
            "validation_checks_passed": 17,
            "validation_checks_failed": 0
        }

    def reject(self, report):

        result = self.security.validate(report)

        self.assertIs(result["allowed"], False)
        self.assertIs(
            result["integrity_verified"], False
        )

    def test_01_valid_pipeline(self):

        result = self.security.validate(self.fixture())

        self.assertIs(result["allowed"], True)
        self.assertEqual(result["stages_verified"], 5)
        self.assertEqual(result["checks_verified"], 17)
        self.assertEqual(result["checks_failed"], 0)

    def test_02_invalid_report(self):

        for value in (None, [], "invalid", 42):
            with self.subTest(value=value):
                self.reject(value)

    def test_03_missing_pipeline(self):

        report = self.fixture()
        del report["pipeline"]
        self.reject(report)

    def test_04_empty_pipeline(self):

        report = self.fixture()
        report["pipeline"] = []
        self.reject(report)

    def test_05_missing_stage(self):

        report = self.fixture()
        report["pipeline"].pop()
        self.reject(report)

    def test_06_extra_stage(self):

        report = self.fixture()
        report["pipeline"].append(
            report["pipeline"][0].copy()
        )
        self.reject(report)

    def test_07_duplicate_stage(self):

        report = self.fixture()
        report["pipeline"][1] = (
            report["pipeline"][0].copy()
        )
        self.reject(report)

    def test_08_reordered_stages(self):

        report = self.fixture()
        report["pipeline"].reverse()
        self.reject(report)

    def test_09_unknown_stage(self):

        report = self.fixture()
        report["pipeline"][0]["stage"] = "unknown"
        self.reject(report)

    def test_10_failed_stage_status(self):

        report = self.fixture()
        report["pipeline"][2]["status"] = "FAILED"
        self.reject(report)

    def test_11_incomplete_stage(self):

        report = self.fixture()
        report["pipeline"][2]["completed"] = False
        self.reject(report)

    def test_12_non_boolean_completion(self):

        for value in (1, "true", None):
            with self.subTest(value=value):

                report = self.fixture()
                report["pipeline"][0]["completed"] = value
                self.reject(report)

    def test_13_invalid_stage_record(self):

        report = self.fixture()
        report["pipeline"][0] = "invalid"
        self.reject(report)

    def test_14_invalid_duration(self):

        for value in (
            -1,
            float("nan"),
            float("inf"),
            True,
            "1.0",
            None
        ):
            with self.subTest(value=value):

                report = self.fixture()

                report["pipeline"][0][
                    "processing_time_ms"
                ] = value

                self.reject(report)

    def test_15_missing_validation_records(self):

        report = self.fixture()
        del report["validation_checks"]
        self.reject(report)

    def test_16_invalid_validation_structure(self):

        report = self.fixture()
        report["validation_checks"] = []
        self.reject(report)

    def test_17_missing_validation_check(self):

        report = self.fixture()

        del report["validation_checks"][
            "query_consistency"
        ]

        self.reject(report)

    def test_18_extra_validation_check(self):

        report = self.fixture()
        report["validation_checks"]["unknown"] = True
        self.reject(report)

    def test_19_failed_validation_check(self):

        report = self.fixture()

        report["validation_checks"][
            "reference_integrity"
        ] = False

        self.reject(report)

    def test_20_non_boolean_validation(self):

        for value in (1, "true", None):
            with self.subTest(value=value):

                report = self.fixture()

                report["validation_checks"][
                    "human_review_preserved"
                ] = value

                self.reject(report)

    def test_21_inconsistent_stage_counter(self):

        report = self.fixture()
        report["stages_completed"] = 4
        self.reject(report)

    def test_22_inconsistent_validation_counters(self):

        for field, value in (
            ("validation_checks_total", 16),
            ("validation_checks_passed", 16),
            ("validation_checks_failed", 1),
            ("validation_checks_total", 17.0),
            ("validation_checks_failed", False)
        ):
            with self.subTest(field=field, value=value):

                report = self.fixture()
                report[field] = value
                self.reject(report)

    def test_23_release_denied(self):

        for field in (
            "pipeline_complete",
            "validation_passed",
            "response_release_allowed"
        ):
            with self.subTest(field=field):

                report = self.fixture()
                report[field] = False
                self.reject(report)

    def test_24_valid_coordinated_records(self):

        from copy import deepcopy

        report = self.fixture()
        report["evidence_intelligence"] = deepcopy(report)
        report["communication_path"] = "SCIENTIFIC"
        report["status"] = "COORDINATED"

        result = self.security.validate_coordinated(
            report
        )

        self.assertIs(result["allowed"], True)

    def test_25_coordinated_record_manipulation(self):

        from copy import deepcopy

        report = self.fixture()
        report["evidence_intelligence"] = deepcopy(report)
        report["communication_path"] = "SCIENTIFIC"
        report["status"] = "COORDINATED"

        mutations = (
            ("processing_time_ms", 999),
            ("completed", 1),
            ("status", "FAILED")
        )

        for field, value in mutations:

            with self.subTest(field=field):

                altered = deepcopy(report)
                altered["pipeline"][0][field] = value

                result = (
                    self.security.validate_coordinated(
                        altered
                    )
                )

                self.assertIs(result["allowed"], False)


if __name__ == "__main__":
    unittest.main()
