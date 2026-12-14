import re
import secrets
import threading
import time

from copy import deepcopy

from core.context_security import ContextSecurity
from core.ethics import EthicsEngine


class TrustedContextStore:

    VERSION = "1.0.0"

    MAX_SESSIONS = 1000

    SESSION_PATTERN = re.compile(
        r"[a-f0-9]{64}"
    )

    SUBJECT_PATTERN = re.compile(
        r"^(?:what is|what are|define|"
        r"describe|explain|tell me about)"
        r"\s+(.+)$",
        re.IGNORECASE
    )

    def __init__(
        self,
        ethics=None,
        clock=None
    ):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.clock = (
            clock if clock is not None
            else time.time
        )

        self.engine = ContextSecurity(
            ethics=self.ethics,
            clock=self.clock
        )

        self.records = {}

        self.lock = threading.RLock()

    def valid_session(self, session_id):

        return (
            isinstance(session_id, str)
            and self.SESSION_PATTERN.fullmatch(
                session_id
            ) is not None
        )

    def new_session(self):

        return secrets.token_hex(32)

    def extract_subject(self, question):

        if not isinstance(question, str):
            return None

        if not 1 <= len(question) <= 500:
            return None

        if self.ethics.detect_private_information(
            question
        ):
            return None

        normalized = " ".join(
            question.strip().split()
        ).rstrip("?.!")

        match = self.SUBJECT_PATTERN.fullmatch(
            normalized
        )

        if match is None:
            return None

        subject = match.group(1).strip()

        if not self.engine.safe_subject(subject):
            return None

        # Reject compound questions and
        # unresolved conversational references.

        if re.search(
            r"\b(?:and|or|but|it|this|that|"
            r"they|them|you|your|my|me|"
            r"more|further|ignore|execute)\b",
            subject,
            re.IGNORECASE
        ):
            return None

        return subject

    def canonical_subject(self, subject):

        words = subject.lower().split()

        if words and words[0] in {
            "a", "an", "the"
        }:
            words = words[1:]

        normalized = []

        for word in words:

            if (
                len(word) > 4
                and word.endswith("s")
                and not word.endswith("ss")
            ):
                word = word[:-1]

            normalized.append(word)

        return " ".join(normalized)

    def evidence_matches(
        self,
        subject,
        report
    ):

        if not isinstance(report, dict):
            return False

        nested = report.get(
            "evidence_intelligence"
        )

        if not isinstance(nested, dict):
            return False

        references = nested.get("references")

        if not isinstance(references, list):
            return False

        expected = self.canonical_subject(
            subject
        )

        if not expected:
            return False

        for reference in references:

            if not isinstance(reference, dict):
                continue

            title = reference.get("title")

            if not isinstance(title, str):
                continue

            if (
                self.canonical_subject(title)
                == expected
            ):
                return True

        return False

    def prune(self):

        with self.lock:

            if self.ethics.is_shutdown():

                self.records.clear()

                return

            expired = []

            for session_id, context in (
                self.records.items()
            ):

                try:

                    valid = (
                        self.engine.validate_context(
                            context
                        )
                    )

                except Exception:

                    valid = False

                if not valid:

                    expired.append(session_id)

            for session_id in expired:

                self.records.pop(
                    session_id, None
                )

    def save(
        self,
        session_id,
        question,
        report
    ):

        with self.lock:

            if not self.valid_session(session_id):
                return False

            # Never retain stale context after
            # an unsuccessful replacement.

            self.records.pop(
                session_id, None
            )

            try:

                if self.ethics.is_shutdown():

                    self.records.clear()

                    return False

                permission = self.ethics.authorize(
                    "analyze_knowledge",
                    {
                        "operation":
                            "temporary_context_creation"
                    }
                )

                if permission.get("allowed") is not True:
                    return False

                subject = self.extract_subject(
                    question
                )

                if subject is None:
                    return False

                if not isinstance(report, dict):
                    return False

                nested = report.get(
                    "evidence_intelligence"
                )

                if not isinstance(nested, dict):
                    return False

                if nested.get("question") != question.strip():
                    return False

                if not self.evidence_matches(
                    subject, report
                ):
                    return False

                context = self.engine.create_context(
                    subject, report
                )

                if context is None:
                    return False

                self.prune()

                if len(self.records) >= self.MAX_SESSIONS:
                    return False

                if self.ethics.is_shutdown():

                    self.records.clear()

                    return False

                self.records[session_id] = deepcopy(
                    context
                )

                return True

            except Exception:

                return False

    def get(self, session_id):

        with self.lock:

            if not self.valid_session(session_id):
                return None

            self.prune()

            if self.ethics.is_shutdown():

                self.records.clear()

                return None

            context = self.records.get(
                session_id
            )

            if context is None:
                return None

            return deepcopy(context)

    def resolve(
        self,
        session_id,
        message
    ):

        with self.lock:

            context = self.get(session_id)

            return self.engine.resolve(
                message, context
            )

    def clear(self, session_id):

        with self.lock:

            if not self.valid_session(session_id):
                return False

            self.records.pop(
                session_id, None
            )

            return True

    def clear_all(self):

        with self.lock:

            self.records.clear()

    def status(self):

        with self.lock:

            self.prune()

            return {
                "module": "Trusted Context Store",
                "version": self.VERSION,
                "active_contexts": len(self.records),
                "maximum_contexts": self.MAX_SESSIONS,
                "expiration_seconds":
                    self.engine.MAX_CONTEXT_AGE,
                "storage": "TEMPORARY_SERVER_MEMORY",
                "persistent_storage": False,
                "external_ai_used": False,
                "network_access_performed": False
            }
