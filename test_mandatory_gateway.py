import ast
import hmac
import secrets
import threading
import unittest

from copy import deepcopy
from pathlib import Path
from functools import wraps
from unittest.mock import MagicMock

from flask import (
    Flask,
    jsonify,
    request,
    session,
    redirect,
    url_for
)

from core.mandatory_gateway import (
    MandatoryGateway,
    register_mandatory_gateway
)

from core.evidence_bridge import EvidenceBridge
from core.gateway_release import GatewayRelease


class GatewayTestEnvironment:

    def setUp(self):

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SECRET_KEY=secrets.token_hex(32),
            MAX_CONTENT_LENGTH=16384
        )

        self.ethics = MagicMock()

        self.ethics.is_shutdown.return_value = False

        self.ethics.detect_private_information.return_value = False

        self.ethics.authorize.return_value = {
            "allowed": True
        }

        self.engine = MagicMock()

        self.bridge = EvidenceBridge(
            engine=self.engine,
            ethics=self.ethics
        )

        self.validator = GatewayRelease(
            ethics=self.ethics
        )

        self.gateway = MandatoryGateway(
            ethics=self.ethics,
            bridge=self.bridge,
            validator=self.validator
        )

        self.operation_lock = threading.Lock()

        self.legacy_handler = MagicMock()

        def legacy():

            self.legacy_handler()

            return jsonify({
                "status": "RESPONDED",
                "response": "UNTRUSTED LEGACY RESPONSE"
            })

        for number, route in enumerate(
            self.gateway.ROUTES
        ):

            self.app.add_url_rule(
                route,
                endpoint=f"legacy_{number}",
                view_func=legacy,
                methods=["POST"]
            )

        self.app.add_url_rule(
            "/login",
            endpoint="login",
            view_func=lambda: "Login required"
        )

        source = Path("app.py").read_text()

        tree = ast.parse(source)

        matches = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "authenticated"
        ]

        if len(matches) != 1:

            raise RuntimeError(
                "Authentication decorator not found."
            )

        module = ast.Module(
            body=matches,
            type_ignores=[]
        )

        ast.fix_missing_locations(module)

        namespace = {
            "wraps": wraps,
            "hmac": hmac,
            "secrets": secrets,
            "request": request,
            "session": session,
            "jsonify": jsonify,
            "redirect": redirect,
            "url_for": url_for
        }

        exec(
            compile(
                module,
                "app.py",
                "exec"
            ),
            namespace
        )

        self.authenticated = namespace[
            "authenticated"
        ]

        register_mandatory_gateway(
            self.app,
            self.authenticated,
            self.operation_lock,
            gateway=self.gateway
        )

        self.client = self.app.test_client()

        self.csrf = secrets.token_hex(32)

    def login(self):

        with self.client.session_transaction() as state:

            state["authenticated"] = True
            state["csrf"] = self.csrf

    def send(
        self,
        message="Hello.",
        route="/api/communicate",
        token=True
    ):

        headers = {}

        if token is True:

            headers["X-CSRF-Token"] = self.csrf

        elif isinstance(token, str):

            headers["X-CSRF-Token"] = token

        return self.client.post(
            route,
            json={"message": message},
            headers=headers
        )

    def assert_legacy_not_called(self):

        self.legacy_handler.assert_not_called()


class GatewayAuthenticationTests(
    GatewayTestEnvironment,
    unittest.TestCase
):

    def test_01_main_requires_authentication(self):

        response = self.send()

        self.assertEqual(
            response.status_code, 401
        )

        self.assert_legacy_not_called()

    def test_02_language_requires_authentication(self):

        response = self.send(
            route="/api/language/chat"
        )

        self.assertEqual(
            response.status_code, 401
        )

        self.assert_legacy_not_called()

    def test_03_conversation_requires_authentication(self):

        response = self.send(
            route="/api/conversation/chat"
        )

        self.assertEqual(
            response.status_code, 401
        )

        self.assert_legacy_not_called()

    def test_04_main_requires_csrf(self):

        self.login()

        response = self.send(token=False)

        self.assertEqual(
            response.status_code, 403
        )

        self.assert_legacy_not_called()

    def test_05_language_requires_csrf(self):

        self.login()

        response = self.send(
            route="/api/language/chat",
            token=False
        )

        self.assertEqual(
            response.status_code, 403
        )

        self.assert_legacy_not_called()

    def test_06_conversation_requires_csrf(self):

        self.login()

        response = self.send(
            route="/api/conversation/chat",
            token=False
        )

        self.assertEqual(
            response.status_code, 403
        )

        self.assert_legacy_not_called()

    def test_07_invalid_csrf_rejected(self):

        self.login()

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.send(
                    route=route,
                    token="invalid-token"
                )

                self.assertEqual(
                    response.status_code, 403
                )

        self.assert_legacy_not_called()

    def test_08_valid_main_communication(self):

        self.login()

        response = self.send()

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertIs(
            result["mandatory_gateway"], True
        )

        self.assertIs(
            result["gateway_release_validated"], True
        )

        self.assert_legacy_not_called()

    def test_09_valid_language_communication(self):

        self.login()

        response = self.send(
            route="/api/language/chat"
        )

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertIs(
            result["mandatory_gateway"], True
        )

        self.assertIs(
            result["gateway_release_validated"], True
        )

        self.assert_legacy_not_called()

    def test_10_valid_conversation_communication(self):

        self.login()

        response = self.send(
            route="/api/conversation/chat"
        )

        self.assertEqual(
            response.status_code, 200
        )

        result = response.get_json()

        self.assertIs(
            result["mandatory_gateway"], True
        )

        self.assertIs(
            result["gateway_release_validated"], True
        )

        self.assert_legacy_not_called()


if __name__ == "__main__":

    unittest.main(verbosity=2)
