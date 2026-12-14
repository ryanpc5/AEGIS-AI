import math


class PipelineIntegrity:

    VERSION = "1.0.0"

    EXPECTED_STAGES = (
        ("knowledge_retrieval", "RETRIEVED"),
        ("evidence_classification", "CLASSIFIED"),
        ("evidence_evaluation", "EVALUATED"),
        ("answer_construction", "CONSTRUCTED"),
        ("answer_validation", "VALIDATED")
    )

    REQUIRED_CHECKS = (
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

    @staticmethod
    def reject(reason):

        return {
            "allowed": False,
            "reason": reason,
            "integrity_verified": False
        }

    @staticmethod
    def valid_duration(value):

        if type(value) not in (int, float):
            return False

        try:
            return math.isfinite(value) and value >= 0

        except (OverflowError, ValueError):
            return False

    def validate(self, report):

        if not isinstance(report, dict):
            return self.reject("INVALID_PIPELINE_REPORT")

        if report.get("status") != "COMPLETED":
            return self.reject("PIPELINE_NOT_COMPLETED")

        for flag in (
            "pipeline_complete",
            "validation_passed",
            "response_release_allowed"
        ):
            if report.get(flag) is not True:
                return self.reject("PIPELINE_RELEASE_DENIED")

        stages = report.get("pipeline")

        if not isinstance(stages, list):
            return self.reject("INVALID_STAGE_RECORDS")

        if len(stages) != len(self.EXPECTED_STAGES):
            return self.reject("INVALID_STAGE_COUNT")

        completed = 0
        observed_names = set()

        for record, expected in zip(
            stages,
            self.EXPECTED_STAGES
        ):

            if not isinstance(record, dict):
                return self.reject("INVALID_STAGE_RECORD")

            name = record.get("stage")
            status = record.get("status")

            if not isinstance(name, str):
                return self.reject("INVALID_STAGE_NAME")

            if name in observed_names:
                return self.reject("DUPLICATE_STAGE")

            observed_names.add(name)

            if name != expected[0]:
                return self.reject("STAGE_SEQUENCE_MISMATCH")

            if status != expected[1]:
                return self.reject("STAGE_STATUS_MISMATCH")

            if record.get("completed") is not True:
                return self.reject("STAGE_INCOMPLETE")

            if not self.valid_duration(
                record.get("processing_time_ms")
            ):
                return self.reject("INVALID_STAGE_DURATION")

            completed += 1

        checks = report.get("validation_checks")

        if not isinstance(checks, dict):
            return self.reject("INVALID_VALIDATION_RECORDS")

        if set(checks) != set(self.REQUIRED_CHECKS):
            return self.reject("VALIDATION_IDENTITIES_MISMATCH")

        for name in self.REQUIRED_CHECKS:

            if checks[name] is not True:
                return self.reject("VALIDATION_CHECK_FAILED")

        passed = sum(
            value is True
            for value in checks.values()
        )

        failed = len(checks) - passed

        calculated = {
            "stages_completed": completed,
            "validation_checks_total": len(checks),
            "validation_checks_passed": passed,
            "validation_checks_failed": failed
        }

        for name, expected in calculated.items():

            actual = report.get(name)

            if type(actual) is not int:
                return self.reject("INVALID_COUNTER_TYPE")

            if actual != expected:
                return self.reject("COUNTER_MISMATCH")

        return {
            "allowed": True,
            "reason": "PIPELINE_INTEGRITY_PASSED",
            "integrity_verified": True,
            "stages_verified": completed,
            "checks_verified": passed,
            "checks_failed": failed,
            "independently_verified": False
        }

    def validate_coordinated(self, report):

        if not isinstance(report, dict):
            return self.reject("INVALID_COORDINATED_REPORT")

        if report.get("communication_path") != "SCIENTIFIC":
            return self.reject("INVALID_COMMUNICATION_PATH")

        nested = report.get("evidence_intelligence")

        result = self.validate(nested)

        if result.get("allowed") is not True:
            return result

        # Validate the outer records separately.
        # Equality alone does not distinguish True from 1.

        outer = dict(report)
        outer["status"] = "COMPLETED"
        outer["pipeline_complete"] = True

        outer_result = self.validate(outer)

        if outer_result.get("allowed") is not True:
            return outer_result

        for field in (
            "pipeline",
            "validation_checks",
            "stages_completed",
            "validation_checks_total",
            "validation_checks_passed",
            "validation_checks_failed"
        ):

            if report.get(field) != nested.get(field):
                return self.reject("RECORD_INTEGRITY_MISMATCH")

        return result
