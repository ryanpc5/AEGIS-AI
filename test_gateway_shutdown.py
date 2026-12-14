import unittest

from unittest.mock import patch

from test_mandatory_gateway import GatewayTestEnvironment


class GatewayShutdownTests(
    GatewayTestEnvironment,
    unittest.TestCase
):

    ROUTES = (
        "/api/communicate",
        "/api/language/chat",
        "/api/conversation/chat"
    )

    def assert_blocked(self, response, code):

        self.assertEqual(
            response.status_code,
            code
        )

        result = response.get_json()

        self.assertIsInstance(result, dict)

        self.assertIs(
            result.get("response_release_allowed"),
            False
        )

        self.assertIs(
            result.get("scientific_answer_available"),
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

        self.assert_legacy_not_called()

    def test_01_shutdown_blocks_communication(self):

        self.login()

        self.ethics.is_shutdown.return_value = True

        for route in self.ROUTES:

            with self.subTest(route=route):

                response = self.send(
                    message="Hello.",
                    route=route
                )

                self.assert_blocked(response, 423)

                self.assertFalse(
                    self.operation_lock.locked()
                )

    def test_02_shutdown_prevents_bridge_execution(self):

        self.login()

        self.ethics.is_shutdown.return_value = True

        with patch.object(
            self.bridge,
            "enhance"
        ) as enhance:

            for route in self.ROUTES:

                response = self.send(
                    message="Hello.",
                    route=route
                )

                self.assert_blocked(response, 423)

            enhance.assert_not_called()

        self.engine.answer.assert_not_called()

    def test_03_authorization_denied(self):

        self.login()

        self.ethics.authorize.return_value = {
            "allowed": False,
            "reason": "TEST_AUTHORIZATION_DENIED"
        }

        with patch.object(
            self.bridge,
            "enhance"
        ) as enhance:

            for route in self.ROUTES:

                response = self.send(
                    message="Hello.",
                    route=route
                )

                self.assert_blocked(response, 403)

                self.assertFalse(
                    self.operation_lock.locked()
                )

            enhance.assert_not_called()

    def test_04_overlapping_operations_blocked(self):

        self.login()

        self.operation_lock.acquire()

        try:

            with patch.object(
                self.bridge,
                "enhance"
            ) as enhance:

                for route in self.ROUTES:

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                    self.assert_blocked(response, 409)

                enhance.assert_not_called()

        finally:

            self.operation_lock.release()

    def test_05_existing_lock_preserved(self):

        self.login()

        self.operation_lock.acquire()

        try:

            for route in self.ROUTES:

                response = self.send(
                    message="Hello.",
                    route=route
                )

                self.assert_blocked(response, 409)

                self.assertTrue(
                    self.operation_lock.locked()
                )

        finally:

            if self.operation_lock.locked():

                self.operation_lock.release()

    def test_06_shutdown_during_bridge_processing(self):

        self.login()

        original_enhance = self.bridge.enhance

        def interrupted_bridge(*args, **kwargs):

            result = original_enhance(
                *args,
                **kwargs
            )

            self.ethics.is_shutdown.return_value = True

            return result

        for route in self.ROUTES:

            with self.subTest(route=route):

                self.ethics.is_shutdown.return_value = False

                with patch.object(
                    self.bridge,
                    "enhance",
                    side_effect=interrupted_bridge
                ):

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                self.assert_blocked(response, 423)

                self.assertFalse(
                    self.operation_lock.locked()
                )

    def test_07_shutdown_during_validation(self):

        self.login()

        gateway = self.app.extensions[
            "aegis_mandatory_gateway"
        ]

        original_validate = gateway.validator.validate

        def interrupted_validation(*args, **kwargs):

            result = original_validate(
                *args,
                **kwargs
            )

            self.ethics.is_shutdown.return_value = True

            return result

        for route in self.ROUTES:

            with self.subTest(route=route):

                self.ethics.is_shutdown.return_value = False

                with patch.object(
                    gateway.validator,
                    "validate",
                    side_effect=interrupted_validation
                ):

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                self.assert_blocked(response, 423)

                self.assertFalse(
                    self.operation_lock.locked()
                )

    def test_08_bridge_exception_releases_lock(self):

        self.login()

        for route in self.ROUTES:

            with self.subTest(route=route):

                with patch.object(
                    self.bridge,
                    "enhance",
                    side_effect=RuntimeError(
                        "SYNTHETIC_BRIDGE_FAILURE"
                    )
                ):

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                self.assert_blocked(response, 500)

                self.assertFalse(
                    self.operation_lock.locked()
                )

                self.assertNotIn(
                    "SYNTHETIC_BRIDGE_FAILURE",
                    response.get_data(as_text=True)
                )

    def test_09_validator_exception_releases_lock(self):

        self.login()

        gateway = self.app.extensions[
            "aegis_mandatory_gateway"
        ]

        for route in self.ROUTES:

            with self.subTest(route=route):

                with patch.object(
                    gateway.validator,
                    "validate",
                    side_effect=RuntimeError(
                        "SYNTHETIC_VALIDATOR_FAILURE"
                    )
                ):

                    response = self.send(
                        message="Hello.",
                        route=route
                    )

                self.assert_blocked(response, 500)

                self.assertFalse(
                    self.operation_lock.locked()
                )

                self.assertNotIn(
                    "SYNTHETIC_VALIDATOR_FAILURE",
                    response.get_data(as_text=True)
                )

    def test_10_communication_after_resume(self):

        self.login()

        for route in self.ROUTES:

            with self.subTest(route=route):

                self.ethics.is_shutdown.return_value = True

                blocked = self.send(
                    message="Hello.",
                    route=route
                )

                self.assert_blocked(blocked, 423)

                # Simulate an authorized operator resume.
                self.ethics.is_shutdown.return_value = False

                resumed = self.send(
                    message="Hello.",
                    route=route
                )

                self.assertEqual(
                    resumed.status_code,
                    200
                )

                result = resumed.get_json()

                self.assertEqual(
                    result["status"],
                    "RESPONDED"
                )

                self.assertIs(
                    result["mandatory_gateway"],
                    True
                )

                self.assertIs(
                    result["response_release_allowed"],
                    True
                )

                self.assertFalse(
                    self.operation_lock.locked()
                )

                self.assert_legacy_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)
