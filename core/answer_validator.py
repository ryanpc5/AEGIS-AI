from core.ethics import EthicsEngine
from core.answer_constructor import AnswerConstructor


class AnswerValidator:

    VERSION = "1.0.0"

    def __init__(self, ethics=None):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.constructor = AnswerConstructor(
            ethics=self.ethics
        )

    def validate(
        self,
        constructed_report,
        evaluation_report
    ):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if not isinstance(constructed_report, dict):
            return {"status": "INVALID_REPORT"}

        if not isinstance(evaluation_report, dict):
            return {"status": "INVALID_REPORT"}

        if constructed_report.get(
            "status"
        ) != "CONSTRUCTED":
            return {"status": "INVALID_REPORT"}

        if evaluation_report.get(
            "status"
        ) != "EVALUATED":
            return {"status": "INVALID_REPORT"}

        query = constructed_report.get("query")

        if not isinstance(query, str):
            return {"status": "INVALID_QUERY"}

        if not 1 <= len(query.strip()) <= 500:
            return {"status": "INVALID_QUERY"}

        if query != evaluation_report.get("query"):
            return {"status": "QUERY_MISMATCH"}

        if self.ethics.detect_private_information(
            str(constructed_report)
        ):
            return {"status": "PRIVATE_INFORMATION"}

        authorization = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "answer_validation"}
        )

        if not authorization.get("allowed"):
            return {"status": "BLOCKED"}

        checks = {}
        errors = []

        def check(name, condition):

            checks[name] = bool(condition)

            if not condition:
                errors.append(name)

        # Reconstruct the expected response from
        # the supplied evaluated evidence.

        expected = self.constructor.construct(
            evaluation_report
        )

        if expected.get("status") != "CONSTRUCTED":
            return {
                "status": expected.get(
                    "status", "BLOCKED"
                )
            }

        claims = constructed_report.get("claims")
        references = constructed_report.get(
            "references"
        )

        if not isinstance(claims, list):
            return {"status": "INVALID_REPORT"}

        if not isinstance(references, list):
            return {"status": "INVALID_REPORT"}

        check(
            "query_consistency",
            query == expected["query"]
        )

        check(
            "claim_count_consistency",
            constructed_report.get("claim_count")
            == len(claims)
        )

        check(
            "reference_count_consistency",
            constructed_report.get("reference_count")
            == len(references)
        )

        check(
            "claim_evidence_consistency",
            claims == expected["claims"]
        )

        check(
            "reference_integrity",
            references == expected["references"]
        )

        check(
            "answer_text_integrity",
            constructed_report.get("answer")
            == expected["answer"]
        )

        check(
            "readiness_consistency",
            constructed_report.get("readiness")
            == expected["readiness"]
        )

        check(
            "scientific_availability_consistency",
            constructed_report.get(
                "scientific_answer_available"
            ) is expected[
                "scientific_answer_available"
            ]
        )

        check(
            "uncertainty_preserved",
            constructed_report.get("uncertainty")
            == expected["uncertainty"]
        )

        check(
            "verification_status_preserved",
            constructed_report.get(
                "independently_verified"
            ) is False
        )

        check(
            "human_review_preserved",
            constructed_report.get(
                "human_review_required"
            ) is True
        )

        check(
            "external_ai_disabled",
            constructed_report.get(
                "external_ai_used"
            ) is False
        )

        check(
            "network_access_disabled",
            constructed_report.get(
                "network_access_performed"
            ) is False
        )

        check(
            "automatic_training_disabled",
            constructed_report.get(
                "automatic_training"
            ) is False
        )

        check(
            "automatic_storage_disabled",
            constructed_report.get(
                "automatic_storage"
            ) is False
        )

        conflict = (
            evaluation_report.get(
                "conflict_indicated"
            )
            or evaluation_report.get("readiness")
            == "CONFLICT_REVIEW_REQUIRED"
        )

        check(
            "conflict_protection",
            not conflict
            or (
                not claims
                and constructed_report.get(
                    "scientific_answer_available"
                ) is False
            )
        )

        check(
            "complete_report_integrity",
            constructed_report == expected
        )

        passed = not errors

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        scientific_available = (
            passed
            and expected[
                "scientific_answer_available"
            ]
        )

        if passed:
            answer = expected["answer"]
        else:
            answer = (
                "The constructed response failed "
                "evidence consistency validation. "
                "The scientific answer has been "
                "withheld pending review."
            )

        return {
            "system": "AEGIS AI",
            "module": "Answer Validation",
            "version": self.VERSION,
            "status": "VALIDATED",
            "query": query,
            "validation_passed": passed,
            "validation_complete": True,
            "checks": checks,
            "checks_total": len(checks),
            "checks_passed": sum(
                checks.values()
            ),
            "checks_failed": len(errors),
            "failed_checks": errors,
            "response_release_allowed": passed,
            "scientific_answer_available":
                scientific_available,
            "answer": answer,
            "claims": (
                expected["claims"]
                if passed else []
            ),
            "references": (
                expected["references"]
                if passed else []
            ),
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True,
            "limitations": [
                "Validation checks evidence consistency.",
                "Scientific truth is not independently verified.",
                "Reference authenticity is not verified.",
                "Undetected contradictions may remain.",
                "Supplied evidence provenance requires trust."
            ]
        }
