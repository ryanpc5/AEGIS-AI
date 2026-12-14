import unittest
from copy import deepcopy
from unittest.mock import patch

import test_unified_routing as routing


class UnifiedSafetyTests(unittest.TestCase):

    def setUp(self):
        self.fixture = routing.UnifiedRoutingTests()
        self.fixture.setUp()

        self.unified = self.fixture.unified
        self.bridge = self.fixture.bridge
        self.ethics = self.fixture.ethics
        self.engine = self.fixture.engine

        self.prompt = "What is a black hole?"
        self.language = self.fixture.language_fixture()

        self.private_marker = "SIMULATED_PRIVATE_DATA"

    def run_query(self, prompt=None, language=None):
        return self.unified.integrate(
            self.prompt if prompt is None else prompt,
            self.language if language is None else language
        )

    def assert_blocked(self, result, status):
        self.assertEqual(result["status"], status)

        self.assertIs(
            result["response_release_allowed"], False
        )

        self.assertIs(
            result["scientific_answer_available"], False
        )

        self.assertEqual(result["claims"], [])
        self.assertEqual(result["references"], [])

        self.assertNotIn("answer", result)
        self.assertNotIn(
            self.private_marker, str(result)
        )

    def enable_privacy_detection(self):
        self.ethics.detect_private_information.side_effect = (
            lambda value: self.private_marker in str(value)
        )

    def valid_bridge_response(self):
        result = self.bridge.enhance(
            self.prompt, self.language
        )

        self.assertEqual(result["status"], "RESPONDED")
        return result

    # GROUP 1: PRIVACY PROTECTION

    def test_01_private_prompt(self):
        self.enable_privacy_detection()

        result = self.run_query(
            "Explain " + self.private_marker
        )

        self.assert_blocked(
            result, "PRIVATE_INFORMATION"
        )

        self.engine.answer.assert_not_called()

    def test_02_private_language_response(self):
        self.enable_privacy_detection()

        language = deepcopy(self.language)
        language["response"] = self.private_marker

        self.assert_blocked(
            self.run_query(language=language),
            "WITHHELD"
        )

        self.engine.answer.assert_not_called()

    def test_03_private_general_response(self):
        self.enable_privacy_detection()

        language = self.fixture.language_fixture(
            "greeting"
        )
        language["response"] = self.private_marker

        self.assert_blocked(
            self.run_query("Hello", language),
            "WITHHELD"
        )

    def test_04_private_evidence_answer(self):
        self.enable_privacy_detection()

        self.engine.answer.return_value[
            "answer"
        ] = self.private_marker

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_05_private_evidence_claim(self):
        self.enable_privacy_detection()

        self.engine.answer.return_value["claims"] = [
            {"text": self.private_marker}
        ]

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_06_private_evidence_reference(self):
        self.enable_privacy_detection()

        self.engine.answer.return_value[
            "references"
        ] = [
            {"url": self.private_marker}
        ]

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

    def test_07_final_output_privacy(self):
        valid = self.valid_bridge_response()

        valid["response"] = self.private_marker

        valid["evidence_intelligence"][
            "answer"
        ] = self.private_marker

        self.enable_privacy_detection()

        with patch.object(
            self.bridge,
            "enhance",
            return_value=valid
        ):
            self.assert_blocked(
                self.run_query(), "WITHHELD"
            )

    # GROUP 2: AUTHORIZATION

    def test_08_unified_authorization_denied(self):
        self.ethics.authorize.return_value = {
            "allowed": False
        }

        self.assert_blocked(
            self.run_query(), "BLOCKED"
        )

        self.engine.answer.assert_not_called()

    def test_09_bridge_authorization_denied(self):
        self.ethics.authorize.side_effect = [
            {"allowed": True},
            {"allowed": False}
        ]

        self.assert_blocked(
            self.run_query(), "EVIDENCE_WITHHELD"
        )

        self.engine.answer.assert_not_called()

    def test_10_missing_authorization(self):
        self.ethics.authorize.return_value = {}

        self.assert_blocked(
            self.run_query(), "BLOCKED"
        )

    def test_11_general_authorization_denied(self):
        self.ethics.authorize.return_value = {
            "allowed": False
        }

        language = self.fixture.language_fixture(
            "greeting"
        )

        self.assert_blocked(
            self.run_query("Hello", language),
            "BLOCKED"
        )

    def test_12_authorized_action_scope(self):
        result = self.run_query()

        self.assertEqual(
            result["status"], "COORDINATED"
        )

        calls = self.ethics.authorize.call_args_list

        self.assertEqual(len(calls), 3)

        operations = []

        for call in calls:
            self.assertEqual(
                call.args[0], "analyze_knowledge"
            )
            operations.append(
                call.args[1]["operation"]
            )

        self.assertEqual(
            operations,
            [
                "unified_evidence_integration",
                "mandatory_bridge_routing",
                "bridge_response_validation"
            ]
        )

    # GROUP 3: EMERGENCY SHUTDOWN

    def test_13_shutdown_before_request(self):
        self.ethics.is_shutdown.return_value = True

        self.assert_blocked(
            self.run_query(), "STOPPED"
        )

        self.engine.answer.assert_not_called()

    def test_14_shutdown_before_general_response(self):
        self.ethics.is_shutdown.return_value = True

        language = self.fixture.language_fixture(
            "greeting"
        )

        self.assert_blocked(
            self.run_query("Hello", language),
            "STOPPED"
        )

    def test_15_shutdown_during_authorization(self):

        def authorize(*args, **kwargs):
            self.ethics.is_shutdown.return_value = True
            return {"allowed": True}

        self.ethics.authorize.side_effect = authorize

        self.assert_blocked(
            self.run_query(), "STOPPED"
        )

        self.engine.answer.assert_not_called()

    def test_16_shutdown_during_evidence_engine(self):
        evidence = self.fixture.evidence_fixture()

        def answer(*args, **kwargs):
            self.ethics.is_shutdown.return_value = True
            return evidence

        self.engine.answer.side_effect = answer

        self.assert_blocked(
            self.run_query(), "STOPPED"
        )

    def test_17_shutdown_after_bridge(self):
        valid = self.valid_bridge_response()

        def enhance(*args, **kwargs):
            self.ethics.is_shutdown.return_value = True
            return valid

        with patch.object(
            self.bridge,
            "enhance",
            side_effect=enhance
        ):
            self.assert_blocked(
                self.run_query(), "STOPPED"
            )

    def test_18_shutdown_during_final_privacy_check(self):
        valid = self.valid_bridge_response()

        def privacy_check(value):
            if "'status': 'COORDINATED'" in str(value):
                self.ethics.is_shutdown.return_value = True
            return False

        self.ethics.detect_private_information.side_effect = (
            privacy_check
        )

        with patch.object(
            self.bridge,
            "enhance",
            return_value=valid
        ):
            self.assert_blocked(
                self.run_query(), "STOPPED"
            )

    def test_19_shutdown_status_reporting(self):
        self.ethics.is_shutdown.return_value = True

        status = self.unified.status()

        self.assertIs(
            status["shutdown_active"], True
        )

    def test_20_repeated_shutdown_requests(self):
        self.ethics.is_shutdown.return_value = True

        for attempt in range(5):
            with self.subTest(attempt=attempt):
                self.assert_blocked(
                    self.run_query(), "STOPPED"
                )

        self.engine.answer.assert_not_called()
        self.ethics.authorize.assert_not_called()

    # GROUP 4: RECOVERY AND OPERATIONAL SAFETY

    def test_21_simulated_operator_resume(self):
        self.ethics.is_shutdown.return_value = True

        self.assert_blocked(
            self.run_query(), "STOPPED"
        )

        # Simulate an operator-authorized resume.
        self.ethics.is_shutdown.return_value = False

        result = self.run_query()

        self.assertEqual(
            result["status"], "COORDINATED"
        )

        self.assertIs(
            result["response_release_allowed"], True
        )

    def test_22_no_automatic_operations(self):
        result = self.run_query()

        for flag in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage",
            "independently_verified"
        ):
            with self.subTest(flag=flag):
                self.assertIs(result[flag], False)

    def test_23_human_review_preserved(self):
        result = self.run_query()

        self.assertIs(
            result["human_review_required"], True
        )

        self.assertIs(
            result["evidence_intelligence"][
                "human_review_required"
            ],
            True
        )

    def test_24_safe_exception_handling(self):
        with patch.object(
            self.bridge,
            "enhance",
            side_effect=RuntimeError(
                self.private_marker
            )
        ):
            self.assert_blocked(
                self.run_query(),
                "EVIDENCE_INTEGRATION_ERROR"
            )

    def test_25_recovery_after_failed_operation(self):
        with patch.object(
            self.bridge,
            "enhance",
            side_effect=RuntimeError(
                "Simulated temporary failure"
            )
        ):
            self.assert_blocked(
                self.run_query(),
                "EVIDENCE_INTEGRATION_ERROR"
            )

        result = self.run_query()

        self.assertEqual(
            result["status"], "COORDINATED"
        )

        self.assertIs(
            result["validation_passed"], True
        )

        self.assertIs(
            result["response_release_allowed"], True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
