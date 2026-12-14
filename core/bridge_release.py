from core.ethics import EthicsEngine
from core.pipeline_integrity import PipelineIntegrity


class BridgeRelease:

    VERSION = "1.0.0"

    RESTRICTED_FLAGS = (
        "external_ai_used",
        "network_access_performed",
        "automatic_training",
        "automatic_storage",
        "independently_verified"
    )

    def __init__(
        self,
        ethics=None,
        integrity=None
    ):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.integrity = (
            integrity if integrity is not None
            else PipelineIntegrity()
        )

    def reject(self, reason):

        return {
            "status": "WITHHELD",
            "reason": reason,
            "allowed": False,
            "response_release_allowed": False,
            "scientific_answer_available": False,
            "integrity_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "claims": [],
            "references": []
        }

    def validate(self, question, evidence):

        try:

            if self.ethics.is_shutdown():

                return self.reject(
                    "SYSTEM_SHUTDOWN"
                )

            if not isinstance(question, str):

                return self.reject(
                    "INVALID_QUESTION"
                )

            question = question.strip()

            if not 1 <= len(question) <= 500:

                return self.reject(
                    "INVALID_QUESTION"
                )

            if self.ethics.detect_private_information(
                question
            ):

                return self.reject(
                    "PRIVATE_INFORMATION"
                )

            permission = self.ethics.authorize(
                "analyze_knowledge",
                {
                    "operation":
                        "bridge_response_validation"
                }
            )

            if permission.get("allowed") is not True:

                return self.reject(
                    "AUTHORIZATION_DENIED"
                )

            if not isinstance(evidence, dict):

                return self.reject(
                    "INVALID_EVIDENCE_REPORT"
                )

            if evidence.get("status") != "COMPLETED":

                return self.reject(
                    "EVIDENCE_NOT_COMPLETED"
                )

            if evidence.get("question") != question:

                return self.reject(
                    "QUESTION_MISMATCH"
                )

            if evidence.get("validation_passed") is not True:

                return self.reject(
                    "VALIDATION_FAILED"
                )

            if evidence.get(
                "response_release_allowed"
            ) is not True:

                return self.reject(
                    "RELEASE_NOT_AUTHORIZED"
                )

            integrity = self.integrity.validate(
                evidence
            )

            if integrity.get("allowed") is not True:

                return self.reject(
                    "PIPELINE_INTEGRITY_FAILED"
                )

            if integrity.get(
                "integrity_verified"
            ) is not True:

                return self.reject(
                    "PIPELINE_INTEGRITY_UNVERIFIED"
                )

            for flag in self.RESTRICTED_FLAGS:

                if evidence.get(flag) is not False:

                    return self.reject(
                        "RESTRICTED_FLAG_MISMATCH"
                    )

            if evidence.get(
                "human_review_required"
            ) is not True:

                return self.reject(
                    "HUMAN_REVIEW_REQUIRED"
                )

            answer = evidence.get("answer")

            if (
                not isinstance(answer, str)
                or not answer.strip()
            ):

                return self.reject(
                    "INVALID_ANSWER"
                )

            available = evidence.get(
                "scientific_answer_available"
            )

            if type(available) is not bool:

                return self.reject(
                    "INVALID_AVAILABILITY_FLAG"
                )

            claims = evidence.get("claims")

            references = evidence.get("references")

            if not isinstance(claims, list):

                return self.reject(
                    "INVALID_CLAIMS"
                )

            if not isinstance(references, list):

                return self.reject(
                    "INVALID_REFERENCES"
                )

            if (
                type(evidence.get("claim_count"))
                is not int
                or evidence["claim_count"]
                != len(claims)
            ):

                return self.reject(
                    "CLAIM_COUNT_MISMATCH"
                )

            if (
                type(evidence.get("reference_count"))
                is not int
                or evidence["reference_count"]
                != len(references)
            ):

                return self.reject(
                    "REFERENCE_COUNT_MISMATCH"
                )

            if available:

                if not claims or not references:

                    return self.reject(
                        "MISSING_SCIENTIFIC_SUPPORT"
                    )

                if evidence.get("readiness") != (
                    "PRIMARY_EVIDENCE_AVAILABLE"
                ):

                    return self.reject(
                        "INVALID_EVIDENCE_READINESS"
                    )

            else:

                if claims or references:

                    return self.reject(
                        "UNSUPPORTED_SCIENTIFIC_CONTENT"
                    )

                if evidence.get("readiness") not in (
                    "INSUFFICIENT_EVIDENCE",
                    "CONFLICT_REVIEW_REQUIRED"
                ):

                    return self.reject(
                        "INVALID_EVIDENCE_READINESS"
                    )

            reference_numbers = set()

            for reference in references:

                if not isinstance(reference, dict):

                    return self.reject(
                        "INVALID_REFERENCE_RECORD"
                    )

                number = reference.get("number")

                if (
                    type(number) is not int
                    or number < 1
                    or number in reference_numbers
                ):

                    return self.reject(
                        "INVALID_REFERENCE_NUMBER"
                    )

                reference_numbers.add(number)

                if reference.get(
                    "independently_verified"
                ) is not False:

                    return self.reject(
                        "INVALID_REFERENCE_VERIFICATION"
                    )

            claim_ids = set()

            for claim in claims:

                if not isinstance(claim, dict):

                    return self.reject(
                        "INVALID_CLAIM_RECORD"
                    )

                claim_id = claim.get("claim_id")

                if (
                    type(claim_id) is not int
                    or claim_id < 1
                    or claim_id in claim_ids
                ):

                    return self.reject(
                        "INVALID_CLAIM_IDENTIFIER"
                    )

                claim_ids.add(claim_id)

                text = claim.get("text")

                if (
                    not isinstance(text, str)
                    or not text.strip()
                    or text not in answer
                ):

                    return self.reject(
                        "CLAIM_TEXT_MISMATCH"
                    )

                numbers = claim.get(
                    "reference_numbers"
                )

                if (
                    not isinstance(numbers, list)
                    or not numbers
                ):

                    return self.reject(
                        "MISSING_CLAIM_REFERENCES"
                    )

                for number in numbers:

                    if (
                        type(number) is not int
                        or number not in reference_numbers
                    ):

                        return self.reject(
                            "INVALID_CLAIM_REFERENCE"
                        )

                if claim.get(
                    "independently_verified"
                ) is not False:

                    return self.reject(
                        "INVALID_CLAIM_VERIFICATION"
                    )

            if self.ethics.detect_private_information(
                str(evidence)
            ):

                return self.reject(
                    "PRIVATE_INFORMATION"
                )

            if self.ethics.is_shutdown():

                return self.reject(
                    "SYSTEM_SHUTDOWN"
                )

            return {
                "status": "VALIDATED",
                "reason":
                    "BRIDGE_RELEASE_CHECKS_PASSED",
                "allowed": True,
                "response_release_allowed": True,
                "scientific_answer_available":
                    available,
                "integrity_verified": True,
                "stages_verified":
                    integrity["stages_verified"],
                "checks_verified":
                    integrity["checks_verified"],
                "independently_verified": False,
                "human_review_required": True,
                "external_ai_used": False,
                "network_access_performed": False,
                "automatic_training": False,
                "automatic_storage": False
            }

        except Exception:

            return self.reject(
                "BRIDGE_RELEASE_FAILURE"
            )
