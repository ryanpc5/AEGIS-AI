import unittest

from unittest.mock import patch

from test_mandatory_gateway import (
    GatewayTestEnvironment
)


class GatewayPrivacyTests(
    GatewayTestEnvironment,
    unittest.TestCase
):

    def setUp(self):

        super().setUp()

        self.login()

        self.headers = {
            "X-CSRF-Token": self.csrf
        }

    def assert_rejected(
        self,
        response,
        expected_status,
        expected_reason
    ):

        self.assertEqual(
            response.status_code,
            expected_status
        )

        result = response.get_json()

        self.assertIsInstance(
            result, dict
        )

        self.assertEqual(
            result["status"],
            expected_reason
        )

        self.assertIs(
            result["response_release_allowed"],
            False
        )

        self.assertIs(
            result["scientific_answer_available"],
            False
        )

        self.assertEqual(
            result["claims"], []
        )

        self.assertEqual(
            result["references"], []
        )

        self.assertNotIn(
            "response", result
        )

        self.assert_legacy_not_called()

        self.engine.answer.assert_not_called()

        self.assertFalse(
            self.operation_lock.locked()
        )

    def test_01_missing_json_request(self):

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.client.post(
                    route,
                    headers=self.headers
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_REQUEST"
                )

    def test_02_malformed_json(self):

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.client.post(
                    route,
                    data='{"message":',
                    content_type="application/json",
                    headers=self.headers
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_REQUEST"
                )

    def test_03_invalid_json_structure(self):

        values = [
            [],
            ["Hello."],
            "Hello.",
            123,
            True
        ]

        for value in values:

            with self.subTest(value=value):

                response = self.client.post(
                    "/api/communicate",
                    json=value,
                    headers=self.headers
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_REQUEST"
                )

    def test_04_missing_message_field(self):

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.client.post(
                    route,
                    json={},
                    headers=self.headers
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_MESSAGE"
                )

    def test_05_invalid_message_types(self):

        values = [
            None,
            123,
            1.5,
            True,
            [],
            {},
            ["Hello."]
        ]

        for value in values:

            with self.subTest(value=value):

                response = self.send(
                    message=value
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_MESSAGE"
                )

    def test_06_empty_message(self):

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.send(
                    message="",
                    route=route
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_MESSAGE"
                )

    def test_07_whitespace_only_message(self):

        values = [
            " ",
            "     ",
            "\t",
            "\n",
            " \t\n "
        ]

        for value in values:

            with self.subTest(value=repr(value)):

                response = self.send(
                    message=value
                )

                self.assert_rejected(
                    response,
                    400,
                    "INVALID_MESSAGE"
                )

    def test_08_excessive_message_length(self):

        for route in self.gateway.ROUTES:

            for length in (501, 1000, 5000):

                with self.subTest(
                    route=route,
                    length=length
                ):

                    response = self.send(
                        message="A" * length,
                        route=route
                    )

                    self.assert_rejected(
                        response,
                        400,
                        "INVALID_MESSAGE"
                    )

    def test_09_private_information_in_request(self):

        marker = "PRIVATE_TEST_MARKER"

        self.ethics.detect_private_information.side_effect = (
            lambda text: marker in str(text)
        )

        with patch.object(
            self.bridge,
            "enhance",
            wraps=self.bridge.enhance
        ) as bridge_call:

            for route in self.gateway.ROUTES:

                with self.subTest(route=route):

                    response = self.send(
                        message=marker,
                        route=route
                    )

                    self.assert_rejected(
                        response,
                        400,
                        "PRIVATE_INFORMATION"
                    )

                    self.assertNotIn(
                        marker,
                        response.get_data(as_text=True)
                    )

            bridge_call.assert_not_called()

    def test_10_private_information_in_response(self):

        marker = "PRIVATE_TEST_MARKER"

        original = {
            "status": "RESPONDED",
            "intent": "unknown",
            "response": ""
        }

        valid = self.bridge.enhance(
            "Hello.",
            original
        )

        self.assertEqual(
            valid["status"],
            "RESPONDED"
        )

        valid["response"] = marker

        self.ethics.detect_private_information.side_effect = (
            lambda text: marker in str(text)
        )

        with patch.object(
            self.bridge,
            "enhance",
            return_value=valid
        ):

            for route in self.gateway.ROUTES:

                with self.subTest(route=route):

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                    self.assert_rejected(
                        response,
                        503,
                        "VALIDATION_FAILED"
                    )

                    self.assertNotIn(
                        marker,
                        response.get_data(as_text=True)
                    )


if __name__ == "__main__":

    unittest.main(verbosity=2)
