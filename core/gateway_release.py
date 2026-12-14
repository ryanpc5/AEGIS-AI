from core.ethics import EthicsEngine
from core.pipeline_integrity import PipelineIntegrity


class GatewayRelease:

    VERSION = "1.0.0"

    RESTRICTED_FLAGS = (
        "external_ai_used",
        "network_access_performed",
        "automatic_training",
        "automatic_storage",
        "automatic_memory_storage",
        "independently_verified"
    )

    GENERAL_ROUTES = (
        "GENERAL",
        "PERSONAL",
        "RESEARCH",
        "CLARIFICATION"
    )

    def __init__(self, ethics=None):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.integrity = PipelineIntegrity()

    def reject(self, reason):

        return {
            "status": "WITHHELD",
            "reason": reason,
            "allowed": False,
            "response_release_allowed": False
        }

    def validate(self, message, result):

        try:

            if self.ethics.is_shutdown():
                return self.reject("SYSTEM_SHUTDOWN")

            if not isinstance(message, str):
                return self.reject("INVALID_MESSAGE")

            message = message.strip()

            if not 1 <= len(message) <= 500:
                return self.reject("INVALID_MESSAGE")

            if self.ethics.detect_private_information(message):
                return self.reject("PRIVATE_INFORMATION")

            if not isinstance(result, dict):
                return self.reject("INVALID_RESPONSE")

            permission = self.ethics.authorize(
                "analyze_knowledge",
                {
                    "operation":
                        "gateway_response_validation"
                }
            )

            if permission.get("allowed") is not True:
                return self.reject("AUTHORIZATION_DENIED")

            if result.get("status") != "RESPONDED":
                return self.reject("RESPONSE_UNAVAILABLE")

            if result.get(
                "response_release_allowed"
            ) is not True:
                return self.reject("RELEASE_DENIED")

            if result.get(
                "independent_routing_used"
            ) is not True:
                return self.reject("ROUTING_UNVERIFIED")

            if result.get(
                "human_review_required"
            ) is not True:
                return self.reject("HUMAN_REVIEW_REQUIRED")

            for flag in self.RESTRICTED_FLAGS:

                if result.get(flag) is not False:
                    return self.reject(
                        "RESTRICTED_FLAG_MISMATCH"
                    )

            answer = result.get("response")

            if (
                not isinstance(answer, str)
                or not answer.strip()
            ):
                return self.reject("INVALID_ANSWER")

            available = result.get(
                "scientific_answer_available"
            )

            if type(available) is not bool:
                return self.reject(
                    "INVALID_AVAILABILITY"
                )

            claims = result.get("claims")
            references = result.get("references")

            if not isinstance(claims, list):
                return self.reject("INVALID_CLAIMS")

            if not isinstance(references, list):
                return self.reject("INVALID_REFERENCES")

            if result.get("context_used") is not False:
                return self.reject("UNTRUSTED_CONTEXT")

            if result.get("recalled_memories") != []:
                return self.reject("UNEXPECTED_MEMORY")

            if result.get(
                "long_term_memory_used"
            ) is not False:
                return self.reject("UNEXPECTED_MEMORY")

            route = result.get("routing_decision")

            if route == "SCIENTIFIC":

                if result.get(
                    "communication_path"
                ) != "SCIENTIFIC":
                    return self.reject("PATH_MISMATCH")

                for flag in (
                    "evidence_pipeline_used",
                    "validation_passed",
                    "bridge_release_validated",
                    "evidence_response_locked"
                ):

                    if result.get(flag) is not True:
                        return self.reject(
                            "SCIENTIFIC_VALIDATION_FAILED"
                        )

                evidence = result.get(
                    "evidence_intelligence"
                )

                release = result.get("bridge_release")

                if not isinstance(evidence, dict):
                    return self.reject("MISSING_EVIDENCE")

                if not isinstance(release, dict):
                    return self.reject("MISSING_RELEASE")

                if evidence.get("question") != message:
                    return self.reject("QUESTION_MISMATCH")

                if evidence.get("answer") != answer:
                    return self.reject("ANSWER_MISMATCH")

                if evidence.get("claims") != claims:
                    return self.reject("CLAIM_MISMATCH")

                if evidence.get("references") != references:
                    return self.reject("REFERENCE_MISMATCH")

                if evidence.get(
                    "scientific_answer_available"
                ) is not available:
                    return self.reject(
                        "AVAILABILITY_MISMATCH"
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
                        "PIPELINE_UNVERIFIED"
                    )

                if release.get("status") != "VALIDATED":
                    return self.reject(
                        "INVALID_RELEASE_STATUS"
                    )

                for flag in (
                    "allowed",
                    "response_release_allowed",
                    "integrity_verified",
                    "human_review_required"
                ):

                    if release.get(flag) is not True:
                        return self.reject(
                            "BRIDGE_RELEASE_FAILED"
                        )

                if (
                    type(release.get("stages_verified"))
                    is not int
                    or release["stages_verified"] != 5
                    or type(release.get("checks_verified"))
                    is not int
                    or release["checks_verified"] != 17
                ):
                    return self.reject(
                        "INCOMPLETE_RELEASE"
                    )

                if release.get(
                    "scientific_answer_available"
                ) is not available:
                    return self.reject(
                        "RELEASE_AVAILABILITY_MISMATCH"
                    )

                if available and (
                    not claims or not references
                ):
                    return self.reject(
                        "MISSING_SCIENTIFIC_SUPPORT"
                    )

            elif route in self.GENERAL_ROUTES:

                if result.get(
                    "communication_path"
                ) != "GENERAL":
                    return self.reject("PATH_MISMATCH")

                if result.get(
                    "evidence_pipeline_used"
                ) is not False:
                    return self.reject("UNEXPECTED_PIPELINE")

                if result.get("validation_passed") is not None:
                    return self.reject("UNEXPECTED_VALIDATION")

                if available:
                    return self.reject(
                        "UNEXPECTED_SCIENTIFIC_ANSWER"
                    )

                if (
                    "evidence_intelligence" in result
                    or "bridge_release" in result
                ):
                    return self.reject(
                        "UNEXPECTED_EVIDENCE_REPORT"
                    )

            else:
                return self.reject("UNSUPPORTED_ROUTE")

            if not available and (claims or references):
                return self.reject(
                    "UNSUPPORTED_SCIENTIFIC_CONTENT"
                )

            if self.ethics.detect_private_information(
                str(result)
            ):
                return self.reject("PRIVATE_INFORMATION")

            if self.ethics.is_shutdown():
                return self.reject("SYSTEM_SHUTDOWN")

            return {
                "status": "VALIDATED",
                "reason": "GATEWAY_RELEASE_CHECKS_PASSED",
                "allowed": True,
                "response_release_allowed": True,
                "routing_decision": route,
                "scientific_answer_available": available,
                "independently_verified": False,
                "human_review_required": True
            }

        except Exception:

            return self.reject(
                "GATEWAY_VALIDATION_FAILURE"
            )
