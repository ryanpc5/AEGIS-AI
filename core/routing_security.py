import re

from core.tokenizer import Tokenizer
from core.semantics import SemanticEngine


class RoutingSecurity:

    VERSION = "1.0.0"

    MAX_MESSAGE_LENGTH = 500

    GENERAL_MESSAGES = frozenset({
        "hello",
        "hi",
        "hey",
        "good morning",
        "good evening",
        "goodbye",
        "bye",
        "see you",
        "thank you",
        "thanks",
        "who are you",
        "what are you",
        "what is your name",
        "what is aegis",
        "what is aegis ai",
        "what is your mission",
        "what is your purpose",
        "what is your goal",
        "why do you exist",
        "system status",
        "status",
        "what is your status",
        "what is your current status",
        "how are you",
        "what is your system status",
        "how much have you learned",
        "what is your progress",
        "what are your capabilities"
    })

    PERSONAL_MESSAGES = frozenset({
        "what do you remember about me",
        "what do you remember",
        "what have i told you",
        "show my memories",
        "recall our previous conversations",
        "what are my preferences",
        "what are my interests",
        "what research interests have i shared",
        "what preferences have i shared"
    })

    FOLLOW_UP_MESSAGES = frozenset({
        "tell me more",
        "tell me more about it",
        "what else",
        "continue",
        "explain further",
        "more information",
        "how does it work",
        "why is that",
        "what about that"
    })

    SCIENTIFIC_INTENTS = frozenset({
        "knowledge_question",
        "explanation",
        "comparison"
    })

    KNOWLEDGE_PATTERN = re.compile(
        r"\b(?:"
        r"what|why|how|when|where|which|who|"
        r"explain|describe|define|compare|"
        r"versus|difference|calculate|"
        r"tell me about|teach me|"
        r"what do you remember about"
        r")\b"
    )

    RESEARCH_PATTERN = re.compile(
        r"^(?:please )?"
        r"(?:research|investigate|look up|"
        r"find information about)"
        r"(?:\s+.+)?$"
    )

    def __init__(self):

        self.tokenizer = Tokenizer()
        self.semantics = SemanticEngine()

    def decision(
        self,
        route,
        reason,
        topics=None
    ):

        return {
            "status": "ASSESSED",
            "route": route,
            "reason": reason,
            "scientific_pipeline_required":
                route == "SCIENTIFIC",
            "clarification_required":
                route == "CLARIFICATION",
            "personal_memory_requested":
                route == "PERSONAL",
            "research_authorization_required":
                route == "RESEARCH",
            "candidate_topics": topics or [],
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "automatic_action": False
        }

    def invalid(self):

        result = self.decision(
            "BLOCKED",
            "INVALID_ROUTING_INPUT"
        )

        result["status"] = "INVALID_INPUT"

        return result

    def assess(self, message, original=None):

        if not isinstance(message, str):
            return self.invalid()

        message = message.strip()

        if not 1 <= len(message) <= self.MAX_MESSAGE_LENGTH:
            return self.invalid()

        if original is None:
            original = {}

        if not isinstance(original, dict):
            return self.invalid()

        try:

            normalized = self.tokenizer.normalize(
                message
            )

            words = " ".join(
                self.tokenizer.tokenize(message)
            )

            if not words:
                return self.invalid()

            analysis = self.semantics.analyze(message)

            candidates = analysis.get(
                "candidate_topics", []
            )

            topics = [
                item["topic"]
                for item in candidates
                if isinstance(item, dict)
                and isinstance(
                    item.get("topic"), str
                )
            ]

            # Only complete, recognized messages
            # qualify for protected conversation.

            if words in self.GENERAL_MESSAGES:

                return self.decision(
                    "GENERAL",
                    "EXACT_GENERAL_MESSAGE"
                )

            # Personal memory must be explicitly
            # requested, not inferred from pronouns.

            if words in self.PERSONAL_MESSAGES:

                return self.decision(
                    "PERSONAL",
                    "EXPLICIT_PERSONAL_MEMORY_REQUEST"
                )

            # Unresolved references must not
            # release an unvalidated factual answer.

            if words in self.FOLLOW_UP_MESSAGES:

                return self.decision(
                    "CLARIFICATION",
                    "SUBJECT_REFERENCE_REQUIRED"
                )

            # Explicit research commands require
            # the existing authorization process.

            if (
                self.RESEARCH_PATTERN.fullmatch(words)
                and not self.KNOWLEDGE_PATTERN.search(words)
                and "?" not in normalized
            ):

                return self.decision(
                    "RESEARCH",
                    "EXPLICIT_RESEARCH_REQUEST",
                    topics
                )

            # Scientific library usage requires
            # scientific validation.

            if original.get(
                "scientific_library_used"
            ) is True:

                return self.decision(
                    "SCIENTIFIC",
                    "SCIENTIFIC_LIBRARY_EVIDENCE",
                    topics
                )

            # Inspect actual message content
            # independently of upstream intent.

            if topics:

                return self.decision(
                    "SCIENTIFIC",
                    "KNOWLEDGE_DOMAIN_DETECTED",
                    topics
                )

            if self.KNOWLEDGE_PATTERN.search(words):

                return self.decision(
                    "SCIENTIFIC",
                    "FACTUAL_REQUEST_DETECTED"
                )

            if analysis.get(
                "intent"
            ) in self.SCIENTIFIC_INTENTS:

                return self.decision(
                    "SCIENTIFIC",
                    "INDEPENDENT_SCIENTIFIC_INTENT"
                )

            # Upstream scientific intent can
            # strengthen, but not weaken routing.

            intent = original.get("intent")

            if (
                isinstance(intent, str)
                and intent in self.SCIENTIFIC_INTENTS
            ):

                return self.decision(
                    "SCIENTIFIC",
                    "UPSTREAM_SCIENTIFIC_INTENT"
                )

            if "?" in normalized:

                return self.decision(
                    "SCIENTIFIC",
                    "UNCLASSIFIED_QUESTION"
                )

            return self.decision(
                "CLARIFICATION",
                "REQUEST_NOT_RELIABLY_CLASSIFIED"
            )

        except Exception:

            result = self.decision(
                "BLOCKED",
                "ROUTING_ASSESSMENT_FAILED"
            )

            result["status"] = "ROUTING_ERROR"

            return result
