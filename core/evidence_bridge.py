from copy import deepcopy

from core.ethics import EthicsEngine
from core.evidence_intelligence import EvidenceIntelligence
from core.bridge_policy import BridgePolicy
from core.bridge_release import BridgeRelease


class EvidenceBridge:

    VERSION = "2.0.0"

    PROTECTED_INTENTS = frozenset({
        "greeting",
        "identity",
        "mission",
        "system_status",
        "farewell",
        "research_request",
        "follow_up"
    })

    SCIENTIFIC_INTENTS = frozenset({
        "knowledge_question",
        "explanation",
        "comparison"
    })

    def __init__(
        self,
        engine=None,
        ethics=None
    ):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.engine = (
            engine if engine is not None
            else EvidenceIntelligence(
                ethics=self.ethics
            )
        )

        self.policy = BridgePolicy(
            ethics=self.ethics
        )

        self.release = BridgeRelease(
            ethics=self.ethics
        )

    def status(self):

        return {
            "system": "AEGIS AI",
            "module": "Evidence Communication Bridge",
            "version": self.VERSION,
            "shutdown_active":
                self.ethics.is_shutdown(),
            "protected_intents":
                sorted(self.PROTECTED_INTENTS),
            "scientific_intents":
                sorted(self.SCIENTIFIC_INTENTS),
            "independent_routing_enabled": True,
            "mandatory_release_validation": True,
            "trusted_context_connected": False,
            "external_ai_used": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def blocked(self, status):

        return {
            "system": "AEGIS AI",
            "status": status,
            "response": (
                "The requested communication "
                "could not be safely completed."
            ),
            "response_release_allowed": False,
            "scientific_answer_available": False,
            "evidence_pipeline_used": False,
            "claims": [],
            "references": [],
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def select_path(self, original):

        # Legacy compatibility method.
        # Not used for active bridge routing.

        if not isinstance(original, dict):
            return "BLOCKED"

        if original.get("status") != "RESPONDED":
            return "UNCHANGED"

        intent = original.get("intent")

        if isinstance(intent, str):

            if intent in self.PROTECTED_INTENTS:
                return "GENERAL"

            if intent in self.SCIENTIFIC_INTENTS:
                return "SCIENTIFIC"

        if original.get("scientific_library_used") is True:
            return "SCIENTIFIC"

        return "GENERAL"

    def finalize(self, result):

        if self.ethics.is_shutdown():
            return self.blocked("STOPPED")

        if self.ethics.detect_private_information(
            str(result)
        ):
            return self.blocked(
                "PRIVATE_INFORMATION"
            )

        if self.ethics.is_shutdown():
            return self.blocked("STOPPED")

        return result

    def restricted_response(self, decision):

        response = decision.get("response")

        if (
            not isinstance(response, str)
            or not response.strip()
        ):
            return self.blocked(
                "INVALID_RESTRICTED_RESPONSE"
            )

        route = decision.get("route")

        intents = {
            "GENERAL": "general",
            "PERSONAL": "personal_memory",
            "RESEARCH": "research_request",
            "CLARIFICATION": "clarification"
        }

        result = {
            "system": "AEGIS AI",
            "status": "RESPONDED",
            "response": response,
            "intent": intents[route],
            "topic": None,
            "communication_path": "GENERAL",
            "routing_decision": route,
            "routing_reason": decision["reason"],
            "independent_routing_used": True,
            "response_release_allowed": True,
            "scientific_answer_available": False,
            "scientific_library_used": False,
            "evidence_pipeline_used": False,
            "validation_passed": None,
            "claims": [],
            "references": [],
            "evidence": [],
            "analysis": {},
            "context_used": False,
            "recalled_memories": [],
            "long_term_memory_used": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "automatic_memory_storage": False,
            "independently_verified": False,
            "human_review_required": True
        }

        return self.finalize(result)

    def enhance(self, message, original):

        try:

            if self.ethics.is_shutdown():
                return self.blocked("STOPPED")

            if not isinstance(message, str):
                return self.blocked("INVALID_QUERY")

            message = message.strip()

            if not 1 <= len(message) <= 500:
                return self.blocked("INVALID_QUERY")

            if self.ethics.detect_private_information(
                message
            ):
                return self.blocked(
                    "PRIVATE_INFORMATION"
                )

            if not isinstance(original, dict):
                return self.blocked(
                    "INVALID_RESPONSE"
                )

            if original.get("status") != "RESPONDED":
                return self.blocked(
                    "UPSTREAM_RESPONSE_UNAVAILABLE"
                )

            decision = self.policy.assess(
                message, original
            )

            if not isinstance(decision, dict):
                return self.blocked(
                    "INVALID_ROUTING_RESULT"
                )

            if self.ethics.is_shutdown():
                return self.blocked("STOPPED")

            if decision.get("status") != "ASSESSED":
                return self.blocked("BLOCKED")

            for flag in (
                "external_ai_used",
                "network_access_performed",
                "automatic_training",
                "automatic_storage",
                "automatic_action"
            ):

                if decision.get(flag) is not False:
                    return self.blocked(
                        "ROUTING_FLAG_MISMATCH"
                    )

            if decision.get(
                "response_release_allowed"
            ) is not False:

                return self.blocked(
                    "INVALID_ROUTING_AUTHORITY"
                )

            route = decision.get("route")

            if route in (
                "GENERAL",
                "PERSONAL",
                "RESEARCH",
                "CLARIFICATION"
            ):

                if decision.get(
                    "scientific_pipeline_required"
                ) is not False:

                    return self.blocked(
                        "ROUTING_CONFLICT"
                    )

                return self.restricted_response(
                    decision
                )

            if route != "SCIENTIFIC":
                return self.blocked(
                    "UNSUPPORTED_ROUTE"
                )

            if decision.get(
                "scientific_pipeline_required"
            ) is not True:

                return self.blocked(
                    "SCIENTIFIC_PIPELINE_REQUIRED"
                )

            question = decision.get("question")

            if question != message:
                return self.blocked(
                    "ROUTING_QUESTION_MISMATCH"
                )

            if self.ethics.is_shutdown():
                return self.blocked("STOPPED")

            try:

                evidence = deepcopy(
                    self.engine.answer(question)
                )

            except Exception:

                return self.blocked(
                    "EVIDENCE_ENGINE_ERROR"
                )

            if self.ethics.is_shutdown():
                return self.blocked("STOPPED")

            release = self.release.validate(
                question, evidence
            )

            if not isinstance(release, dict):
                return self.blocked(
                    "INVALID_RELEASE_RESULT"
                )

            if release.get("allowed") is not True:
                return self.blocked(
                    "EVIDENCE_RELEASE_WITHHELD"
                )

            if (
                release.get("status") != "VALIDATED"
                or release.get(
                    "response_release_allowed"
                ) is not True
                or release.get(
                    "integrity_verified"
                ) is not True
            ):

                return self.blocked(
                    "RELEASE_VALIDATION_FAILED"
                )

            if (
                type(release.get("stages_verified"))
                is not int
                or release["stages_verified"] != 5
                or type(release.get("checks_verified"))
                is not int
                or release["checks_verified"] != 17
            ):

                return self.blocked(
                    "INCOMPLETE_RELEASE_VALIDATION"
                )

            if self.ethics.is_shutdown():
                return self.blocked("STOPPED")

            available = evidence[
                "scientific_answer_available"
            ]

            result = {
                "system": "AEGIS AI",
                "status": "RESPONDED",
                "response": evidence["answer"],
                "intent": "knowledge_question",
                "topic": None,
                "communication_path": "SCIENTIFIC",
                "routing_decision": "SCIENTIFIC",
                "independent_routing_used": True,
                "bridge_release_validated": True,
                "bridge_release": release,
                "evidence_pipeline_used": True,
                "evidence_response_locked": True,
                "response_release_allowed": True,
                "validation_passed": True,
                "scientific_answer_available":
                    available,
                "scientific_library_used":
                    available,
                "claims": evidence["claims"],
                "references": evidence["references"],
                "uncertainty":
                    evidence.get("uncertainty"),
                "evidence_intelligence": evidence,
                "analysis": {},
                "context_used": False,
                "recalled_memories": [],
                "long_term_memory_used": False,
                "independently_verified": False,
                "human_review_required": True,
                "external_ai_used": False,
                "network_access_performed": False,
                "automatic_training": False,
                "automatic_storage": False,
                "automatic_memory_storage": False
            }

            return self.finalize(result)

        except Exception:

            return self.blocked(
                "BRIDGE_PROCESSING_FAILURE"
            )
