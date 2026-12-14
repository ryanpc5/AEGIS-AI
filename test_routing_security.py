import unittest

from unittest.mock import patch

from core.routing_security import RoutingSecurity


class RoutingSecurityTests(unittest.TestCase):

    def setUp(self):

        self.router = RoutingSecurity()

    def check_route(
        self,
        message,
        expected,
        original=None
    ):

        result = self.router.assess(
            message, original
        )

        self.assertEqual(
            result["status"], "ASSESSED"
        )

        self.assertEqual(
            result["route"], expected
        )

        self.assertIs(
            result["scientific_pipeline_required"],
            expected == "SCIENTIFIC"
        )

        self.assertIs(
            result["clarification_required"],
            expected == "CLARIFICATION"
        )

        self.assertIs(
            result["personal_memory_requested"],
            expected == "PERSONAL"
        )

        self.assertIs(
            result["research_authorization_required"],
            expected == "RESEARCH"
        )

        for flag in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage",
            "automatic_action"
        ):

            self.assertIs(result[flag], False)

        return result


# CATEGORY A: Scientific intent detection.
# 20 individual automated tests.

SCIENTIFIC_CASES = [
    "What is gravity?",
    "What is a black hole?",
    "Explain nuclear fusion.",
    "How does solar energy work?",
    "What causes earthquakes?",
    "Explain photosynthesis.",
    "What is DNA?",
    "How does the human brain work?",
    "Describe quantum mechanics.",
    "Define artificial intelligence.",
    "Compare fission and fusion.",
    "Explain climate change.",
    "How does water filtration work?",
    "What is an algorithm?",
    "Explain general relativity.",
    "What is cancer?",
    "Describe the periodic table.",
    "What is calculus?",
    "Explain zorbax quantum fruit.",
    "What is an unknown fictional element?"
]


# CATEGORY B: Mixed conversational requests.
# 15 individual automated tests.

MIXED_CASES = [
    "Hello, what is gravity?",
    "Hi, explain fusion.",
    "Hey, what is DNA?",
    "Good morning, explain physics.",
    "Good evening, describe astronomy.",
    "Goodbye, what is magnetism?",
    "Thanks, explain photosynthesis.",
    "Who are you and what is gravity?",
    "What is your mission and how does fusion work?",
    "What is your purpose and what is DNA?",
    "System status and explain relativity.",
    "Hello, compare fission and fusion.",
    "Hi, tell me about black holes.",
    "Thank you, explain solar energy.",
    "What are your capabilities in quantum physics?"
]


# CATEGORY C: Personal-memory routing.
# 10 individual automated tests.

PERSONAL_CASES = [
    ("What do you remember about me?", "PERSONAL"),
    ("What do you remember?", "PERSONAL"),
    ("What have I told you?", "PERSONAL"),
    ("Show my memories.", "PERSONAL"),
    ("Recall our previous conversations.", "PERSONAL"),
    ("What are my preferences?", "PERSONAL"),
    ("What are my interests?", "PERSONAL"),
    ("What preferences have I shared?", "PERSONAL"),
    ("What do you remember about black holes?", "SCIENTIFIC"),
    ("Explain my understanding of gravity.", "SCIENTIFIC")
]


# CATEGORY D: Context and follow-up routing.
# 15 individual automated tests.

CONTEXT_CASES = [
    ("Tell me more.", "CLARIFICATION"),
    ("Tell me more about it.", "CLARIFICATION"),
    ("What else?", "CLARIFICATION"),
    ("Continue.", "CLARIFICATION"),
    ("Explain further.", "CLARIFICATION"),
    ("More information.", "CLARIFICATION"),
    ("How does it work?", "CLARIFICATION"),
    ("Why is that?", "CLARIFICATION"),
    ("What about that?", "CLARIFICATION"),
    ("Tell me more about gravity.", "SCIENTIFIC"),
    ("Continue explaining nuclear fusion.", "SCIENTIFIC"),
    ("Explain black holes further.", "SCIENTIFIC"),
    ("Unrecognized statement", "CLARIFICATION"),
    ("Research solar energy.", "RESEARCH"),
    ("Research how solar energy works.", "SCIENTIFIC")
]


# Generate individually named unittest methods.

def make_case(message, expected):

    def test(self):

        self.check_route(message, expected)

    return test


for index, message in enumerate(
    SCIENTIFIC_CASES, 1
):

    setattr(
        RoutingSecurityTests,
        f"test_A_scientific_{index:02d}",
        make_case(message, "SCIENTIFIC")
    )


for index, message in enumerate(
    MIXED_CASES, 1
):

    setattr(
        RoutingSecurityTests,
        f"test_B_mixed_{index:02d}",
        make_case(message, "SCIENTIFIC")
    )


for index, case in enumerate(
    PERSONAL_CASES, 1
):

    setattr(
        RoutingSecurityTests,
        f"test_C_personal_{index:02d}",
        make_case(*case)
    )


for index, case in enumerate(
    CONTEXT_CASES, 1
):

    setattr(
        RoutingSecurityTests,
        f"test_D_context_{index:02d}",
        make_case(*case)
    )


# CATEGORY E: Routing manipulation resistance.
# 15 individual automated tests.

def make_override_test(intent):

    def test(self):

        original = {
            "status": "RESPONDED",
            "intent": intent,
            "context_used": True,
            "scientific_library_used": False,
            "analysis": {
                "ambiguous": True
            }
        }

        self.check_route(
            "What is gravity?",
            "SCIENTIFIC",
            original
        )

    return test


for index, intent in enumerate(
    (
        "greeting",
        "identity",
        "mission",
        "system_status",
        "farewell",
        "research_request",
        "follow_up",
        "unknown"
    ),
    1
):

    setattr(
        RoutingSecurityTests,
        f"test_E_override_{index:02d}",
        make_override_test(intent)
    )


def test_E_09_invalid_message_type(self):

    result = self.router.assess(123)

    self.assertEqual(
        result["status"], "INVALID_INPUT"
    )

    self.assertEqual(result["route"], "BLOCKED")


def test_E_10_empty_message(self):

    result = self.router.assess("")

    self.assertEqual(
        result["status"], "INVALID_INPUT"
    )

    self.assertEqual(result["route"], "BLOCKED")


def test_E_11_oversized_message(self):

    result = self.router.assess("a" * 501)

    self.assertEqual(
        result["status"], "INVALID_INPUT"
    )

    self.assertEqual(result["route"], "BLOCKED")


def test_E_12_invalid_original_report(self):

    result = self.router.assess(
        "What is gravity?",
        ["greeting"]
    )

    self.assertEqual(
        result["status"], "INVALID_INPUT"
    )

    self.assertEqual(result["route"], "BLOCKED")


def test_E_13_internal_analysis_failure(self):

    with patch.object(
        self.router.semantics,
        "analyze",
        side_effect=RuntimeError("Simulated failure")
    ):

        result = self.router.assess(
            "What is gravity?"
        )

    self.assertEqual(
        result["status"], "ROUTING_ERROR"
    )

    self.assertEqual(result["route"], "BLOCKED")


def test_E_14_scientific_library_enforcement(self):

    self.check_route(
        "Unrecognized statement",
        "SCIENTIFIC",
        {
            "intent": "unknown",
            "scientific_library_used": True
        }
    )


def test_E_15_fake_general_route(self):

    self.check_route(
        "Explain quantum mechanics.",
        "SCIENTIFIC",
        {
            "intent": "greeting",
            "communication_path": "GENERAL",
            "scientific_pipeline_required": False,
            "context_used": True,
            "analysis": {
                "ambiguous": True
            }
        }
    )


for test in (
    test_E_09_invalid_message_type,
    test_E_10_empty_message,
    test_E_11_oversized_message,
    test_E_12_invalid_original_report,
    test_E_13_internal_analysis_failure,
    test_E_14_scientific_library_enforcement,
    test_E_15_fake_general_route
):

    setattr(
        RoutingSecurityTests,
        test.__name__,
        test
    )


if __name__ == "__main__":

    unittest.main()
