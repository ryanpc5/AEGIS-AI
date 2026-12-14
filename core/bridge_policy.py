import re

from config import MISSION

from core.ethics import EthicsEngine
from core.routing_security import RoutingSecurity
from core.context_security import ContextSecurity


class BridgePolicy:

    VERSION = "1.0.0"

    GENERAL_REPLIES = {
        "hello": "Hello. How can I assist you?",
        "hi": "Hello. How can I assist you?",
        "hey": "Hello. How can I assist you?",
        "good morning": "Good morning. How can I assist you?",
        "good evening": "Good evening. How can I assist you?",
        "goodbye": "Goodbye.",
        "bye": "Goodbye.",
        "see you": "Goodbye.",
        "thank you": "You are welcome.",
        "thanks": "You are welcome."
    }

    IDENTITY_MESSAGES = {
        "who are you",
        "what are you",
        "what is your name",
        "what is aegis",
        "what is aegis ai"
    }

    MISSION_MESSAGES = {
        "what is your mission",
        "what is your purpose",
        "what is your goal",
        "why do you exist"
    }

    STATUS_MESSAGES = {
        "system status",
        "status",
        "what is your status",
        "what is your current status",
        "how are you",
        "what is your system status",
        "how much have you learned",
        "what is your progress",
        "what are your capabilities"
    }

    def __init__(self, ethics=None, router=None):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.router = (
            router if router is not None
            else RoutingSecurity()
        )

    def decision(
        self,
        status,
        route,
        reason,
        question=None,
        response=None
    ):

        return {
            "status": status,
            "route": route,
            "reason": reason,
            "question": question,
            "response": response,
            "scientific_pipeline_required": (
                route == "SCIENTIFIC"
                and status == "ASSESSED"
            ),
            "response_release_allowed": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "automatic_action": False
        }

    def blocked(self, reason):

        return self.decision(
            "BLOCKED",
            "BLOCKED",
            reason
        )

    def general_reply(self, words):

        if words in self.GENERAL_REPLIES:

            return self.GENERAL_REPLIES[words]

        if words in self.IDENTITY_MESSAGES:

            return (
                "I am AEGIS AI, an experimental "
                "intelligence system using local "
                "reasoning and evidence processing."
            )

        if words in self.MISSION_MESSAGES:

            return MISSION

        if words in self.STATUS_MESSAGES:

            return (
                "Please consult the system dashboard "
                "for current capabilities, learning "
                "progress and operational status."
            )

        return None

    def assess(self, message, original=None):

        try:

            if self.ethics.is_shutdown():

                return self.blocked("SYSTEM_SHUTDOWN")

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
                    "INVALID_UPSTREAM_REPORT"
                )

            permission = self.ethics.authorize(
                "analyze_knowledge",
                {
                    "operation":
                        "mandatory_bridge_routing"
                }
            )

            if permission.get("allowed") is not True:

                return self.blocked(
                    "AUTHORIZATION_DENIED"
                )

            # Conservative English-only boundary.
            # Prevent hidden characters from turning
            # mixed requests into protected greetings.

            if not re.fullmatch(
                r"[A-Za-z0-9 .,?!'():;/\-\t\n]+",
                message
            ):

                return self.decision(
                    "ASSESSED",
                    "CLARIFICATION",
                    "UNSUPPORTED_CHARACTERS",
                    response=(
                        "Please restate your question "
                        "using plain English text."
                    )
                )

            normalized = (
                self.router.tokenizer.normalize(
                    message
                )
            )

            words = " ".join(
                self.router.tokenizer.tokenize(
                    message
                )
            )

            # Require exact whole-message matching
            # for protected conversational routes.

            exact = normalized.rstrip("?.!").strip()

            if words in ContextSecurity.FOLLOW_UPS:

                if exact == words:

                    return self.decision(
                        "ASSESSED",
                        "CLARIFICATION",
                        "TRUSTED_CONTEXT_REQUIRED",
                        response=(
                            "Which subject would you "
                            "like me to explain further?"
                        )
                    )

            routing = self.router.assess(
                message, original
            )

            if not isinstance(routing, dict):

                return self.blocked(
                    "INVALID_ROUTING_RESULT"
                )

            if routing.get("status") != "ASSESSED":

                return self.blocked(
                    "ROUTING_FAILED"
                )

            route = routing.get("route")

            if route == "SCIENTIFIC":

                result = self.decision(
                    "ASSESSED",
                    "SCIENTIFIC",
                    "MANDATORY_EVIDENCE_REQUIRED",
                    question=message
                )

            elif route == "GENERAL":

                if exact != words:

                    return self.blocked(
                        "NONEXACT_GENERAL_MESSAGE"
                    )

                response = self.general_reply(words)

                if response is None:

                    return self.blocked(
                        "UNRECOGNIZED_GENERAL_MESSAGE"
                    )

                result = self.decision(
                    "ASSESSED",
                    "GENERAL",
                    "RESTRICTED_GENERAL_REPLY",
                    response=response
                )

            elif route == "PERSONAL":

                if exact != words:

                    return self.blocked(
                        "NONEXACT_PERSONAL_MESSAGE"
                    )

                result = self.decision(
                    "ASSESSED",
                    "PERSONAL",
                    "AUTHORIZED_MEMORY_REQUIRED",
                    response=(
                        "Please use the authorized "
                        "conversation memory interface."
                    )
                )

            elif route == "RESEARCH":

                result = self.decision(
                    "ASSESSED",
                    "RESEARCH",
                    "RESEARCH_APPROVAL_REQUIRED",
                    response=(
                        "Research requires operator "
                        "authorization. Please use "
                        "the research dashboard."
                    )
                )

            elif route == "CLARIFICATION":

                result = self.decision(
                    "ASSESSED",
                    "CLARIFICATION",
                    "SUBJECT_CLARIFICATION_REQUIRED",
                    response=(
                        "Please specify the subject "
                        "or question you want me "
                        "to investigate."
                    )
                )

            else:

                return self.blocked(
                    "UNSUPPORTED_ROUTE"
                )

            if self.ethics.detect_private_information(
                str(result)
            ):

                return self.blocked(
                    "PRIVATE_INFORMATION"
                )

            if self.ethics.is_shutdown():

                return self.blocked(
                    "SYSTEM_SHUTDOWN"
                )

            return result

        except Exception:

            return self.blocked(
                "BRIDGE_POLICY_FAILURE"
            )
