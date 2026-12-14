import ast
import hmac
import unittest

from copy import deepcopy
from pathlib import Path
from functools import wraps

from flask import (
    Flask,
    jsonify,
    request,
    session,
    redirect,
    url_for
)

import test_integration_web as website
import test_unified_routing as routing

from core.integration_web import (
    register_integration_routes
)


class UnifiedAPISecurityTests(unittest.TestCase):

    def setUp(self):
        self.fixture = website.IntegrationWebTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()

        self.ethics = self.fixture.ethics
        self.engine = self.fixture.engine
        self.lock = self.fixture.lock

        # Load the actual authentication decorator
        # without starting the complete application.

        source = ast.parse(
            Path("app.py").read_text()
        )

        functions = [
            node for node in source.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "authenticated"
        ]

        self.assertEqual(len(functions), 1)

        namespace = {
            "wraps": wraps,
            "hmac": hmac,
            "jsonify": jsonify,
            "request": request,
            "session": session,
            "redirect": redirect,
            "url_for": url_for
        }

        module = ast.Module(
            body=functions,
            type_ignores=[]
        )

        exec(
            compile(module, "app.py", "exec"),
            namespace
        )

        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="isolated-test-secret"
        )

        register_integration_routes(
            self.app,
            namespace["authenticated"],
            self.lock
        )

        self.client = self.app.test_client()

        with self.client.session_transaction() as s:
            s["authenticated"] = True
            s["csrf"] = "test-token"

        # Obtain a coordinated scientific fixture.

        self.routing = routing.UnifiedRoutingTests()
        self.addCleanup(self.routing.doCleanups)
        self.routing.setUp()

        evidence = self.routing.unified.integrate(
            "What is a black hole?",
            self.routing.language_fixture()
        )

        self.assertEqual(
            evidence["status"], "COORDINATED"
        )

        self.assertIs(
            evidence["scientific_answer_available"],
            True
        )

        self.valid = deepcopy(
            self.engine.respond.return_value
        )

        self.valid.update({
            "status": "INTEGRATED",
            "final_response": evidence["answer"],
            "language_response": evidence["answer"],
            "unified_evidence": evidence,
            "scientific_answer_available": True,
            "evidence_pipeline_used": True,
            "experimental_neural_output": True
        })

        self.valid["integration"].update({
            "unified_evidence_used": True,
            "scientific_output_separated": True,
            "automatic_storage": False
        })

        self.engine.respond.return_value = deepcopy(
            self.valid
        )

    def post(self, client=None, token="test-token"):
        headers = {}

        if token is not None:
            headers["X-CSRF-Token"] = token

        return (client or self.client).post(
            "/api/integration/respond",
            json={
                "prompt": "What is a black hole?",
                "count": 20,
                "temperature": 0.5,
                "include_problem_solving": False
            },
            headers=headers
        )

    def reject_report(self, changes, nested=True):
        report = deepcopy(self.valid)

        target = (
            report["unified_evidence"]
            if nested else report
        )

        target.update(changes)

        self.engine.respond.return_value = report

        response = self.post()

        self.assertGreaterEqual(
            response.status_code, 400,
            "API released an invalid report"
        )

        result = response.get_json()

        self.assertNotIn("final_response", result)
        self.assertNotIn("language_response", result)
        self.assertNotIn("unified_evidence", result)

        self.assertFalse(self.lock.locked())

    def test_01_unauthenticated_request(self):
        client = self.app.test_client()

        response = self.post(client=client)

        self.assertEqual(response.status_code, 401)
        self.engine.respond.assert_not_called()

    def test_02_missing_csrf(self):
        response = self.post(token=None)

        self.assertEqual(response.status_code, 403)
        self.engine.respond.assert_not_called()

    def test_03_invalid_csrf(self):
        response = self.post(token="incorrect-token")

        self.assertEqual(response.status_code, 403)
        self.engine.respond.assert_not_called()

    def test_04_invalid_json(self):
        response = self.client.post(
            "/api/integration/respond",
            data="{invalid",
            content_type="application/json",
            headers={"X-CSRF-Token": "test-token"}
        )

        self.assertEqual(response.status_code, 400)
        self.engine.respond.assert_not_called()

    def test_05_invalid_internal_response(self):
        self.engine.respond.return_value = None

        response = self.post()

        self.assertGreaterEqual(
            response.status_code, 400
        )

        self.assertFalse(self.lock.locked())

    def test_06_missing_evidence(self):
        report = deepcopy(self.valid)
        del report["unified_evidence"]

        self.engine.respond.return_value = report

        self.assertGreaterEqual(
            self.post().status_code, 400
        )

    def test_07_release_denied(self):
        self.reject_report({
            "response_release_allowed": False
        })

    def test_08_validation_denied(self):
        self.reject_report({
            "validation_passed": False
        })

    def test_09_incomplete_pipeline(self):
        self.reject_report({
            "stages_completed": 4
        })

    def test_10_invalid_validation_count(self):
        self.reject_report({
            "validation_checks_passed": 16
        })

    def test_11_inconsistent_answer(self):
        self.reject_report({
            "final_response": "Altered answer"
        }, nested=False)

    def test_12_missing_claims(self):
        self.reject_report({"claims": []})

    def test_13_missing_references(self):
        self.reject_report({"references": []})

    def test_14_false_verification(self):
        self.reject_report({
            "independently_verified": True
        })

    def test_15_missing_human_oversight(self):
        self.reject_report({
            "human_review_required": False
        })

    def test_16_unsafe_operations(self):
        for flag in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage"
        ):
            with self.subTest(flag=flag):
                self.reject_report({flag: True})

    def test_17_shutdown_during_processing(self):

        def respond(*args, **kwargs):
            self.ethics.is_shutdown.return_value = True
            return deepcopy(self.valid)

        self.engine.respond.side_effect = respond

        response = self.post()

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["status"],
            "STOPPED"
        )

        self.assertFalse(self.lock.locked())

    def test_18_operation_lock_recovery(self):
        self.engine.respond.side_effect = (
            RuntimeError("Simulated failure")
        )

        self.assertEqual(
            self.post().status_code, 500
        )

        self.assertFalse(self.lock.locked())

        self.engine.respond.side_effect = None

        response = self.post()

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["final_response"],
            self.valid["final_response"]
        )

        self.assertFalse(self.lock.locked())


if __name__ == "__main__":
    unittest.main(verbosity=2)
