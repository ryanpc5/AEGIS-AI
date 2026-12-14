import math
import re
import time

from core.ethics import EthicsEngine
from core.routing_security import RoutingSecurity
from core.pipeline_integrity import PipelineIntegrity


class ContextSecurity:

    VERSION = "1.0.0"

    MAX_CONTEXT_AGE = 900
    MAX_SUBJECT_LENGTH = 100
    MAX_MESSAGE_LENGTH = 500

    FOLLOW_UPS = {
        "tell me more":
            "Explain {subject} in more detail.",

        "tell me more about it":
            "Explain {subject} in more detail.",

        "what else":
            "What else is known about {subject}?",

        "continue":
            "Explain {subject} in more detail.",

        "explain further":
            "Explain {subject} in more detail.",

        "more information":
            "Provide more information about {subject}.",

        "how does it work":
            "How does {subject} work?",

        "how does it form":
            "How does {subject} form?",

        "why does it happen":
            "Why does {subject} happen?",

        "what causes it":
            "What causes {subject}?",

        "is it dangerous":
            "Is {subject} dangerous?",

        "can it be prevented":
            "Can {subject} be prevented?"
    }

    def __init__(
        self,
        ethics=None,
        router=None,
        clock=None
    ):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.router = (
            router if router is not None
            else RoutingSecurity()
        )

        self.clock = (
            clock if clock is not None
            else time.time
        )

    def result(
        self,
        status,
        reason,
        resolved_question=None
    ):

        return {
            "status": status,
            "reason": reason,
            "resolved_question": resolved_question,
            "context_used": status == "RESOLVED",
            "scientific_pipeline_required":
                status == "RESOLVED",
            "response_release_allowed": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_storage": False,
            "automatic_training": False,
            "automatic_action": False
        }

    def safe_subject(self, subject):

        if not isinstance(subject, str):
            return False

        if not 1 <= len(subject) <= self.MAX_SUBJECT_LENGTH:
            return False

        if subject != subject.strip():
            return False

        if not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9 '\-]*",
            subject
        ):
            return False

        if self.ethics.detect_private_information(
            subject
        ):
            return False

        return True

    def valid_time(self, value):

        return (
            type(value) in (int, float)
            and math.isfinite(value)
            and value >= 0
        )

    def create_context(
        self,
        subject,
        coordinated_report
    ):

        if self.ethics.is_shutdown():
            return None

        if not self.safe_subject(subject):
            return None

        if not isinstance(coordinated_report, dict):
            return None

        if coordinated_report.get("status") != "COORDINATED":
            return None

        if coordinated_report.get("communication_path") != "SCIENTIFIC":
            return None

        if coordinated_report.get("response_release_allowed") is not True:
            return None

        if coordinated_report.get("scientific_answer_available") is not True:
            return None

        integrity = PipelineIntegrity().validate_coordinated(
            coordinated_report
        )

        if integrity.get("allowed") is not True:
            return None

        if self.ethics.is_shutdown():
            return None

        timestamp = self.clock()

        if not self.valid_time(timestamp):
            return None

        return {
            "version": self.VERSION,
            "subject": subject,
            "route": "SCIENTIFIC",
            "created_at": timestamp,
            "previous_validation_passed": True,
            "previous_evidence_available": True
        }

    def validate_context(self, context):

        if not isinstance(context, dict):
            return False

        if context.get("version") != self.VERSION:
            return False

        if context.get("route") != "SCIENTIFIC":
            return False

        if context.get("previous_validation_passed") is not True:
            return False

        if context.get("previous_evidence_available") is not True:
            return False

        if not self.safe_subject(
            context.get("subject")
        ):
            return False

        created = context.get("created_at")
        current = self.clock()

        if not self.valid_time(created):
            return False

        if not self.valid_time(current):
            return False

        age = current - created

        return 0 <= age <= self.MAX_CONTEXT_AGE

    def resolve(self, message, context=None):

        if self.ethics.is_shutdown():

            return self.result(
                "STOPPED",
                "SYSTEM_SHUTDOWN"
            )

        if not isinstance(message, str):

            return self.result(
                "BLOCKED",
                "INVALID_MESSAGE"
            )

        message = message.strip()

        if not 1 <= len(message) <= self.MAX_MESSAGE_LENGTH:

            return self.result(
                "BLOCKED",
                "INVALID_MESSAGE_LENGTH"
            )

        if self.ethics.detect_private_information(
            message
        ):

            return self.result(
                "BLOCKED",
                "PRIVATE_INFORMATION"
            )

        try:

            permission = self.ethics.authorize(
                "analyze_knowledge",
                {"operation": "context_resolution"}
            )

            if permission.get("allowed") is not True:

                return self.result(
                    "BLOCKED",
                    "AUTHORIZATION_DENIED"
                )

            normalized = " ".join(
                self.router.tokenizer.tokenize(
                    message
                )
            )

            template = self.FOLLOW_UPS.get(
                normalized
            )

            if template is None:

                return self.result(
                    "NOT_REQUIRED",
                    "NO_SUPPORTED_CONTEXT_REFERENCE"
                )

            if not self.validate_context(context):

                return self.result(
                    "CLARIFICATION",
                    "MISSING_OR_INVALID_CONTEXT"
                )

            resolved = template.format(
                subject=context["subject"]
            )

            if len(resolved) > self.MAX_MESSAGE_LENGTH:

                return self.result(
                    "BLOCKED",
                    "RESOLVED_MESSAGE_TOO_LONG"
                )

            if self.ethics.detect_private_information(
                resolved
            ):

                return self.result(
                    "BLOCKED",
                    "PRIVATE_INFORMATION"
                )

            routing = self.router.assess(resolved)

            if routing.get("status") != "ASSESSED":

                return self.result(
                    "BLOCKED",
                    "ROUTING_FAILED"
                )

            if routing.get("route") != "SCIENTIFIC":

                return self.result(
                    "BLOCKED",
                    "SCIENTIFIC_ROUTING_REQUIRED"
                )

            if self.ethics.is_shutdown():

                return self.result(
                    "STOPPED",
                    "SYSTEM_SHUTDOWN"
                )

            return self.result(
                "RESOLVED",
                "VALID_SCIENTIFIC_CONTEXT",
                resolved
            )

        except Exception:

            return self.result(
                "BLOCKED",
                "CONTEXT_RESOLUTION_FAILED"
            )
