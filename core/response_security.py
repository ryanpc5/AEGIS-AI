from core.pipeline_integrity import PipelineIntegrity
class ResponseSecurity:
    VERSION = "1.0.0"

    RESTRICTED_FLAGS = (
        "external_ai_used",
        "network_access_performed",
        "automatic_training",
        "automatic_storage",
        "independently_verified"
    )

    @staticmethod
    def reject(reason):
        return {
            "allowed": False,
            "reason": reason
        }

    def validate(self, report):

        if not isinstance(report, dict):
            return self.reject("INVALID_REPORT")

        if report.get("status") != "INTEGRATED":
            return self.reject("INVALID_STATUS")

        evidence = report.get("unified_evidence")

        if not isinstance(evidence, dict):
            return self.reject("MISSING_EVIDENCE")

        if evidence.get("status") != "COORDINATED":
            return self.reject("INVALID_COORDINATION")

        if evidence.get("response_release_allowed") is not True:
            return self.reject("RELEASE_DENIED")

        answer = evidence.get("answer")

        if not isinstance(answer, str) or not answer.strip():
            return self.reject("INVALID_ANSWER")

        if (
            report.get("final_response") != answer
            or report.get("language_response") != answer
        ):
            return self.reject("ANSWER_MISMATCH")

        for flag in self.RESTRICTED_FLAGS:
            if evidence.get(flag) is not False:
                return self.reject("RESTRICTED_OPERATION")

        if evidence.get("human_review_required") is not True:
            return self.reject("OVERSIGHT_REQUIRED")

        claims = evidence.get("claims")
        references = evidence.get("references")
        available = evidence.get(
            "scientific_answer_available"
        )

        if (
            not isinstance(claims, list)
            or not isinstance(references, list)
            or type(available) is not bool
        ):
            return self.reject("INVALID_EVIDENCE_STRUCTURE")

        if report.get(
            "scientific_answer_available"
        ) is not available:
            return self.reject("AVAILABILITY_MISMATCH")

        path = evidence.get("communication_path")

        if path == "SCIENTIFIC":

            for flag in (
                "evidence_pipeline_used",
                "validation_passed",
                "evidence_response_locked"
            ):
                if evidence.get(flag) is not True:
                    return self.reject(
                        "SCIENTIFIC_VALIDATION_REQUIRED"
                    )

            required_counts = {
                "stages_completed": 5,
                "validation_checks_total": 17,
                "validation_checks_passed": 17,
                "validation_checks_failed": 0
            }

            for field, expected in required_counts.items():

                value = evidence.get(field)

                if type(value) is not int or value != expected:
                    return self.reject(
                        "INCOMPLETE_VALIDATION"
                    )

            nested = evidence.get(
                "evidence_intelligence"
            )

            if not isinstance(nested, dict):
                return self.reject(
                    "MISSING_PIPELINE_REPORT"
                )

            if nested.get("status") != "COMPLETED":
                return self.reject(
                    "INCOMPLETE_PIPELINE"
                )

            for flag in (
                "pipeline_complete",
                "validation_passed",
                "response_release_allowed",
                "human_review_required"
            ):
                if nested.get(flag) is not True:
                    return self.reject(
                        "INVALID_PIPELINE_STATE"
                    )

            for flag in self.RESTRICTED_FLAGS:
                if nested.get(flag) is not False:
                    return self.reject(
                        "RESTRICTED_PIPELINE_OPERATION"
                    )

            for field, expected in required_counts.items():

                value = nested.get(field)

                if type(value) is not int or value != expected:
                    return self.reject(
                        "PIPELINE_COUNT_MISMATCH"
                    )

            if (
                nested.get("answer") != answer
                or nested.get("claims") != claims
                or nested.get("references") != references
                or nested.get(
                    "scientific_answer_available"
                ) is not available
            ):
                return self.reject(
                    "PIPELINE_EVIDENCE_MISMATCH"
                )

            if available and (
                not claims or not references
            ):
                return self.reject(
                    "SCIENTIFIC_EVIDENCE_REQUIRED"
                )

            if report.get("evidence_pipeline_used") is not True:
                return self.reject("PIPELINE_FLAG_MISMATCH")

            integrity = (
                PipelineIntegrity().validate_coordinated(
                    evidence
                )
            )

            if integrity.get("allowed") is not True:
                return self.reject(
                    "PIPELINE_INTEGRITY_FAILED"
                )

        elif path == "GENERAL":

            if (
                evidence.get("evidence_pipeline_used")
                is not False
                or available is not False
                or evidence.get("validation_passed")
                is not None
                or report.get("evidence_pipeline_used")
                is not False
            ):
                return self.reject("INVALID_GENERAL_RESPONSE")

        else:
            return self.reject("UNKNOWN_COMMUNICATION_PATH")

        if not available and (claims or references):
            return self.reject("UNEXPECTED_EVIDENCE")

        return {
            "allowed": True,
            "reason": "STRUCTURAL_VALIDATION_PASSED"
        }
