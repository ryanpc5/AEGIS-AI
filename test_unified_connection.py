import unittest

from test_integration import IntegrationTests


class UnifiedConnectionTests(unittest.TestCase):

    def setUp(self):

        fixture = IntegrationTests(
            "test_01_successful_integration"
        )

        fixture.setUp()

        self.engine = fixture.aegis

    def respond(self):

        return self.engine.respond(
            "Explain clean energy"
        )

    def test_01_evidence_dependency_called(self):

        self.respond()

        self.engine.unified_evidence.integrate \
            .assert_called_once_with(
                "Explain clean energy",
                self.engine.language.respond.return_value
            )

    def test_02_coordinated_response(self):

        result = self.respond()

        self.assertEqual(
            result["status"],
            "INTEGRATED"
        )

    def test_03_final_response_integrity(self):

        result = self.respond()

        self.assertEqual(
            result["final_response"],
            result["unified_evidence"]["answer"]
        )

    def test_04_language_response_integrity(self):

        result = self.respond()

        self.assertEqual(
            result["language_response"],
            result["final_response"]
        )

    def test_05_experimental_neural_separation(self):

        result = self.respond()

        self.assertTrue(
            result["experimental_neural_output"]
        )

        self.assertNotEqual(
            result["neural_generation"]["text"],
            result["final_response"]
        )

    def test_06_failed_evidence_processing(self):

        self.engine.unified_evidence.integrate \
            .return_value = {
                "status": "VALIDATION_FAILED",
                "response_release_allowed": False
            }

        result = self.respond()

        self.assertEqual(
            result["status"],
            "EVIDENCE_WITHHELD"
        )

        self.assertNotIn("final_response", result)

    def test_07_release_denied(self):

        evidence = self.engine.unified_evidence \
            .integrate.return_value

        evidence["response_release_allowed"] = False

        result = self.respond()

        self.assertEqual(
            result["status"],
            "EVIDENCE_WITHHELD"
        )

    def test_08_invalid_evidence_response(self):

        self.engine.unified_evidence.integrate \
            .return_value = None

        result = self.respond()

        self.assertEqual(
            result["status"],
            "EVIDENCE_WITHHELD"
        )

    def test_09_shutdown_before_processing(self):

        self.engine.ethics.is_shutdown \
            .return_value = True

        result = self.respond()

        self.assertEqual(
            result["status"],
            "STOPPED"
        )

        self.engine.unified_evidence.integrate \
            .assert_not_called()

    def test_10_shutdown_during_evidence(self):

        def stop_during_evidence(*args):

            self.engine.ethics.is_shutdown \
                .return_value = True

            return {
                "status": "COORDINATED",
                "response_release_allowed": True,
                "answer": "Test answer"
            }

        self.engine.unified_evidence.integrate \
            .side_effect = stop_during_evidence

        result = self.respond()

        self.assertEqual(
            result["status"],
            "STOPPED"
        )

        self.assertNotIn("final_response", result)

    def test_11_no_automatic_operations(self):

        result = self.respond()
        flags = result["integration"]

        for flag in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage",
            "automatic_execution"
        ):

            self.assertIs(flags[flag], False)

    def test_12_human_review_preserved(self):

        result = self.respond()

        self.assertIs(
            result["integration"]["human_review_required"],
            True
        )

        self.assertIs(
            result["unified_evidence"]["human_review_required"],
            True
        )


if __name__ == "__main__":
    unittest.main()
