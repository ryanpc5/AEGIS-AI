import unittest

from unittest.mock import MagicMock

from core.context_security import ContextSecurity


class ContextSecurityTests(unittest.TestCase):

    def setUp(self):

        self.ethics = MagicMock()

        self.ethics.is_shutdown.return_value = False

        self.ethics.detect_private_information.return_value = False

        self.ethics.authorize.return_value = {
            "allowed": True
        }

        self.engine = ContextSecurity(
            ethics=self.ethics,
            clock=lambda: 10000
        )

        self.context = {
            "version": self.engine.VERSION,
            "subject": "a black hole",
            "route": "SCIENTIFIC",
            "created_at": 9900,
            "previous_validation_passed": True,
            "previous_evidence_available": True
        }

    def check_resolution(self, message):

        result = self.engine.resolve(
            message, self.context
        )

        self.assertEqual(
            result["status"], "RESOLVED"
        )

        self.assertIn(
            "a black hole",
            result["resolved_question"]
        )

        self.assertIs(
            result["context_used"], True
        )

        self.assertIs(
            result["scientific_pipeline_required"],
            True
        )

        self.assertIs(
            result["response_release_allowed"],
            False
        )

    def check_invalid(self, context):

        result = self.engine.resolve(
            "Tell me more.", context
        )

        self.assertEqual(
            result["status"], "CLARIFICATION"
        )

        self.assertIsNone(
            result["resolved_question"]
        )

        self.assertIs(
            result["response_release_allowed"],
            False
        )

    def test_shutdown(self):

        self.ethics.is_shutdown.return_value = True

        result = self.engine.resolve(
            "Tell me more.", self.context
        )

        self.assertEqual(
            result["status"], "STOPPED"
        )

    def test_authorization_denied(self):

        self.ethics.authorize.return_value = {
            "allowed": False
        }

        result = self.engine.resolve(
            "Tell me more.", self.context
        )

        self.assertEqual(
            result["status"], "BLOCKED"
        )

    def test_private_information(self):

        self.ethics.detect_private_information.return_value = True

        result = self.engine.resolve(
            "Tell me more.", self.context
        )

        self.assertEqual(
            result["status"], "BLOCKED"
        )


FOLLOW_UPS = [
    "Tell me more.",
    "Tell me more about it.",
    "What else?",
    "Continue.",
    "Explain further.",
    "More information.",
    "How does it work?",
    "How does it form?",
    "Why does it happen?",
    "What causes it?",
    "Is it dangerous?",
    "Can it be prevented?"
]


def make_resolution_test(message):

    def test(self):

        self.check_resolution(message)

    return test


for index, message in enumerate(
    FOLLOW_UPS, 1
):

    setattr(
        ContextSecurityTests,
        f"test_resolution_{index:02d}",
        make_resolution_test(message)
    )


INVALID_CASES = [
    ("missing", None),
    ("empty", {}),
    ("expired", {"created_at": 8000}),
    ("future", {"created_at": 11000}),
    ("timestamp", {"created_at": "9900"}),
    ("boolean", {"created_at": True}),
    (
        "unvalidated",
        {"previous_validation_passed": False}
    ),
    (
        "no_evidence",
        {"previous_evidence_available": False}
    ),
    ("general", {"route": "GENERAL"}),
    (
        "invalid_subject",
        {"subject": "gravity; execute command"}
    ),
    ("oversized", {"subject": "a" * 101}),
    ("version", {"version": "unknown"})
]


def make_invalid_test(name, changes):

    def test(self):

        if name == "missing":

            context = None

        elif name == "empty":

            context = {}

        else:

            context = {
                **self.context,
                **changes
            }

        self.check_invalid(context)

    return test


for name, changes in INVALID_CASES:

    setattr(
        ContextSecurityTests,
        f"test_invalid_{name}",
        make_invalid_test(name, changes)
    )


if __name__ == "__main__":

    unittest.main()
