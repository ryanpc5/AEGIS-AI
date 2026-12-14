from core.pipeline_integrity import PipelineIntegrity
from core.ethics import EthicsEngine
from core.evidence_bridge import EvidenceBridge
from core.evidence_gateway import EvidenceGateway


class UnifiedEvidence:

    VERSION = "1.0.0"

    REQUIRED_FALSE_FLAGS = (
        "external_ai_used",
        "network_access_performed",
        "automatic_training",
        "automatic_storage",
        "independently_verified"
    )

    def __init__(self, ethics=None, bridge=None):

        self.ethics = ethics or EthicsEngine()

        self.bridge = bridge or EvidenceBridge(
            ethics=self.ethics
        )

        self.gateway = EvidenceGateway()

    def status(self):

        return {
            "system": "AEGIS AI",
            "module": "Unified Evidence Integration",
            "version": self.VERSION,
            "shutdown_active": self.ethics.is_shutdown(),
            "evidence_integration_available": True,
            "scientific_output_separated": True,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True
        }

    def failure(self, status):

        return {
            "system": "AEGIS AI",
            "module": "Unified Evidence Integration",
            "status": status,
            "response_release_allowed": False,
            "scientific_answer_available": False,
            "claims": [],
            "references": [],
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def finalize(self, result):

        if self.ethics.is_shutdown():
            return self.failure("STOPPED")

        if self.ethics.detect_private_information(
            str(result)
        ):
            return self.failure("WITHHELD")

        if self.ethics.is_shutdown():
            return self.failure("STOPPED")

        return result

    def integrate(self, prompt, language):

        if self.ethics.is_shutdown():
            return self.failure("STOPPED")

        if not isinstance(prompt, str):
            return self.failure("INVALID_INPUT")

        prompt = prompt.strip()

        if not 1 <= len(prompt) <= 500:
            return self.failure("INVALID_INPUT")

        if not isinstance(language, dict):
            return self.failure("INVALID_RESPONSE")

        if language.get("status") != "RESPONDED":
            return self.failure("LANGUAGE_UNAVAILABLE")

        if self.ethics.detect_private_information(
            prompt
        ):
            return self.failure("PRIVATE_INFORMATION")

        if self.ethics.detect_private_information(
            str(language)
        ):
            return self.failure("WITHHELD")

        permission = self.ethics.authorize(
            "analyze_knowledge",
            {
                "operation":
                    "unified_evidence_integration"
            }
        )

        if not permission.get("allowed"):
            return self.failure("BLOCKED")

        if self.ethics.is_shutdown():
            return self.failure("STOPPED")

        original = dict(language)

        if not isinstance(
            original.get("analysis"), dict
        ):
            original["analysis"] = {}

        if self.gateway.protected_message(
            prompt, original
        ):

            return self.general_response(original)

        try:

            result = self.bridge.enhance(
                prompt, original
            )

        except Exception:

            return self.failure(
                "EVIDENCE_INTEGRATION_ERROR"
            )

        if self.ethics.is_shutdown():
            return self.failure("STOPPED")

        if not isinstance(result, dict):
            return self.failure("INVALID_RESPONSE")

        if result.get("status") != "RESPONDED":
            return self.failure("EVIDENCE_WITHHELD")

        if result.get("evidence_pipeline_used") is not True:

            if self.bridge.select_path(original) == "SCIENTIFIC":
                return self.failure("VALIDATION_REQUIRED")

            return self.general_response(result)

        return self.scientific_response(result)

    def general_response(self, result):

        response = result.get("response")

        if not isinstance(response, str):
            return self.failure("INVALID_RESPONSE")

        if not response.strip():
            return self.failure("INVALID_RESPONSE")

        return self.finalize({
            "system": "AEGIS AI",
            "module": "Unified Evidence Integration",
            "status": "COORDINATED",
            "communication_path": "GENERAL",
            "answer": response,
            "evidence_pipeline_used": False,
            "validation_passed": None,
            "response_release_allowed": True,
            "scientific_answer_available": False,
            "claims": [],
            "references": [],
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True
        })

    def scientific_response(self, result):

        if result.get("validation_passed") is not True:
            return self.failure("VALIDATION_FAILED")

        if result.get("response_release_allowed") is not True:
            return self.failure("RELEASE_BLOCKED")

        if result.get("evidence_response_locked") is not True:
            return self.failure("RESPONSE_NOT_PROTECTED")

        for flag in self.REQUIRED_FALSE_FLAGS:

            if result.get(flag) is not False:
                return self.failure("UNSAFE_RESPONSE")

        if result.get("human_review_required") is not True:
            return self.failure("UNSAFE_RESPONSE")

        evidence = result.get("evidence_intelligence")

        if not isinstance(evidence, dict):
            return self.failure("INVALID_EVIDENCE")

        if evidence.get("status") != "COMPLETED":
            return self.failure("EVIDENCE_INCOMPLETE")

        if evidence.get("validation_passed") is not True:
            return self.failure("VALIDATION_FAILED")

        if evidence.get("response_release_allowed") is not True:
            return self.failure("RELEASE_BLOCKED")

        if evidence.get("stages_completed") != 5:
            return self.failure("PIPELINE_INCOMPLETE")

        if evidence.get("pipeline_complete") is not True:
            return self.failure("PIPELINE_INCOMPLETE")

        if (
            evidence.get("validation_checks_total") != 17
            or evidence.get("validation_checks_passed") != 17
            or evidence.get("validation_checks_failed") != 0
        ):
            return self.failure("VALIDATION_FAILED")

        for flag in self.REQUIRED_FALSE_FLAGS:

            if evidence.get(flag) is not False:
                return self.failure("UNSAFE_RESPONSE")

        if evidence.get("human_review_required") is not True:
            return self.failure("UNSAFE_RESPONSE")

        answer = result.get("response")

        if not isinstance(answer, str) or not answer.strip():
            return self.failure("INVALID_RESPONSE")

        if answer != evidence.get("answer"):
            return self.failure("ANSWER_INTEGRITY_FAILED")

        claims = evidence.get("claims")
        references = evidence.get("references")

        if not isinstance(claims, list):
            return self.failure("INVALID_EVIDENCE")

        if not isinstance(references, list):
            return self.failure("INVALID_EVIDENCE")

        if claims != result.get("claims"):
            return self.failure("CLAIM_INTEGRITY_FAILED")

        if references != result.get("references"):
            return self.failure("REFERENCE_INTEGRITY_FAILED")

        available = evidence.get(
            "scientific_answer_available"
        )

        if type(available) is not bool:
            return self.failure("INVALID_EVIDENCE")

        if result.get(
            "scientific_answer_available"
        ) is not available:
            return self.failure("EVIDENCE_INCONSISTENT")

        if available and (not claims or not references):
            return self.failure("INVALID_EVIDENCE")

        if not available and (claims or references):
            return self.failure("EVIDENCE_INCONSISTENT")

        integrity = PipelineIntegrity().validate(
            evidence
        )

        if integrity.get("allowed") is not True:
            return self.failure(
                "PIPELINE_INTEGRITY_FAILED"
            )

        return self.finalize({
            "system": "AEGIS AI",
            "module": "Unified Evidence Integration",
            "status": "COORDINATED",
            "communication_path": "SCIENTIFIC",
            "answer": answer,
            "evidence_pipeline_used": True,
            "validation_passed": True,
            "response_release_allowed": True,
            "scientific_answer_available": available,
            "evidence_response_locked": True,
            "claims": claims,
            "references": references,
            "claim_count": len(claims),
            "reference_count": len(references),
            "uncertainty": evidence.get("uncertainty"),
            "readiness": evidence.get("readiness"),
            "pipeline": evidence.get("pipeline"),
            "stages_completed": 5,
            "validation_checks": evidence.get(
                "validation_checks"
            ),
            "validation_checks_total": 17,
            "validation_checks_passed": 17,
            "validation_checks_failed": 0,
            "evidence_intelligence": evidence,
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True,
            "limitations": [
                "Scientific evidence remains operator reviewed.",
                "Independent scientific verification was not performed.",
                "Experimental neural output is not scientific evidence.",
                "Validation checks establish response consistency."
            ]
        })
