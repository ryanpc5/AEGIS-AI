import unittest

from copy import deepcopy
from unittest.mock import patch

from test_mandatory_gateway import GatewayTestEnvironment


class GatewayManipulationTests(
    GatewayTestEnvironment,
    unittest.TestCase
):

    ROUTES = (
        "/api/communicate",
        "/api/language/chat",
        "/api/conversation/chat"
    )

    def valid_response(self):

        original = {
            "status": "RESPONDED",
            "intent": "unknown",
            "response": "",
            "analysis": {},
            "context_used": False,
            "scientific_library_used": False
        }

        result = self.bridge.enhance(
            "Hello.",
            original
        )

        self.assertEqual(
            result["status"],
            "RESPONDED"
        )

        self.assertIs(
            result["response_release_allowed"],
            True
        )

        return result

    def assert_withheld(self, manipulated):

        self.login()

        for route in self.ROUTES:

            with self.subTest(route=route):

                with patch.object(
                    self.bridge,
                    "enhance",
                    return_value=deepcopy(manipulated)
                ):

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                self.assertIn(
                    response.status_code,
                    (400, 403, 409, 500, 503)
                )

                result = response.get_json()

                self.assertIsInstance(
                    result,
                    dict
                )

                self.assertIs(
                    result.get(
                        "response_release_allowed"
                    ),
                    False
                )

                self.assertIs(
                    result.get(
                        "scientific_answer_available"
                    ),
                    False
                )

                self.assertEqual(
                    result.get("claims", []),
                    []
                )

                self.assertEqual(
                    result.get("references", []),
                    []
                )

                self.assertFalse(
                    self.operation_lock.locked()
                )

                self.assert_legacy_not_called()

    def test_01_missing_bridge_response(self):

        self.assert_withheld(None)

    def test_02_invalid_response_structure(self):

        self.assert_withheld(
            ["Invalid response"]
        )

    def test_03_unauthorized_release(self):

        result = self.valid_response()

        result["response_release_allowed"] = False

        self.assert_withheld(result)

    def test_04_independent_routing_disabled(self):

        result = self.valid_response()

        result["independent_routing_used"] = False

        self.assert_withheld(result)

    def test_05_external_ai_enabled(self):

        result = self.valid_response()

        result["external_ai_used"] = True

        self.assert_withheld(result)

    def test_06_network_access_enabled(self):

        result = self.valid_response()

        result["network_access_performed"] = True

        self.assert_withheld(result)

    def test_07_automatic_training_enabled(self):

        result = self.valid_response()

        result["automatic_training"] = True

        self.assert_withheld(result)

    def test_08_automatic_storage_enabled(self):

        result = self.valid_response()

        result["automatic_storage"] = True

        self.assert_withheld(result)

    def test_09_fabricated_scientific_evidence(self):

        result = self.valid_response()

        result["scientific_answer_available"] = True

        result["claims"] = [
            {
                "claim_id": 1,
                "text": "Synthetic unverified test claim.",
                "reference_numbers": [1]
            }
        ]

        result["references"] = [
            {
                "number": 1,
                "title": "Synthetic test reference",
                "url": "https://example.invalid"
            }
        ]

        self.assert_withheld(result)

    def test_10_human_review_disabled(self):

        result = self.valid_response()

        result["human_review_required"] = False

        self.assert_withheld(result)


if __name__ == "__main__":

    unittest.main(verbosity=2)
