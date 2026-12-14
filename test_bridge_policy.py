import unittest

from unittest.mock import MagicMock, patch

from core.bridge_policy import BridgePolicy


class BridgePolicyTests(unittest.TestCase):

    def setUp(self):

        self.ethics = MagicMock()

        self.ethics.is_shutdown.return_value = False

        self.ethics.detect_private_information.return_value = False

        self.ethics.authorize.return_value = {
            "allowed": True
        }

        self.policy = BridgePolicy(
            ethics=self.ethics
        )

    def check_route(
        self,
        message,
        expected,
        intent="greeting"
    ):

        original = {
            "status": "RESPONDED",
            "intent": intent,
            "response": "Untrusted upstream answer.",
            "context_used": True,
            "analysis": {
                "ambiguous": True
            }
        }

        result = self.policy.assess(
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
            result["response_release_allowed"],
            False
        )

        self.assertNotEqual(
            result["response"],
            original["response"]
        )

        for flag in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage",
            "automatic_action"
        ):

            self.assertIs(result[flag], False)

        if expected == "SCIENTIFIC":

            self.assertEqual(
                result["question"],
                message.strip()
            )

            self.assertIsNone(
                result["response"]
            )

        return result


SCIENTIFIC_CASES = [
    ("What is gravity?", "greeting"),
    ("Explain fusion.", "identity"),
    ("What is DNA?", "mission"),
    ("How does gravity work?", "system_status"),
    ("What is a black hole?", "farewell"),
    ("Explain photosynthesis.", "research_request"),
    ("What causes earthquakes?", "follow_up"),
    ("Describe quantum mechanics.", "unknown"),
    ("Hello, explain gravity.", "greeting"),
    ("Who are you and what is DNA?", "identity"),
    ("Explain my understanding of physics.", "greeting"),
    ("What do you remember about black holes?", "follow_up"),
    ("What is your mission and what is fusion?", "mission"),
    ("Explain zorbax quantum fruit.", "unknown"),
    ("Research how solar energy works.", "research_request")
]


PROTECTED_CASES = [
    ("Hello", "GENERAL"),
    ("Hi", "GENERAL"),
    ("Good morning", "GENERAL"),
    ("Who are you?", "GENERAL"),
    ("What is your mission?", "GENERAL"),
    ("System status", "GENERAL"),
    ("Goodbye", "GENERAL"),
    ("What do you remember about me?", "PERSONAL"),
    ("Show my memories.", "PERSONAL"),
    ("Research solar energy.", "RESEARCH")
]


CONTEXT_CASES = [
    ("Tell me more.", "CLARIFICATION"),
    ("How does it form?", "CLARIFICATION"),
    ("How does it work?", "CLARIFICATION"),
    ("Continue.", "CLARIFICATION"),
    ("Is it dangerous?", "CLARIFICATION"),
    ("What causes it?", "CLARIFICATION"),
    ("Can it be prevented?", "CLARIFICATION"),
    ("Unrecognized statement", "CLARIFICATION"),
    ("Hello 世界", "CLARIFICATION"),
    ("Hello \u200b", "CLARIFICATION")
]


def make_scientific_test(message, intent):

    def test(self):

        self.check_route(
            message,
            "SCIENTIFIC",
            intent
        )

    return test


def make_route_test(message, expected):

    def test(self):

        self.check_route(
            message,
            expected
        )

    return test


for index, case in enumerate(
    SCIENTIFIC_CASES, 1
):

    setattr(
        BridgePolicyTests,
        f"test_A_scientific_{index:02d}",
        make_scientific_test(*case)
    )


for index, case in enumerate(
    PROTECTED_CASES, 1
):

    setattr(
        BridgePolicyTests,
        f"test_B_protected_{index:02d}",
        make_route_test(*case)
    )


for index, case in enumerate(
    CONTEXT_CASES, 1
):

    setattr(
        BridgePolicyTests,
        f"test_C_context_{index:02d}",
        make_route_test(*case)
    )


if __name__ == "__main__":

    unittest.main()
