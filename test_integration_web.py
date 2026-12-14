import tempfile
import threading
import unittest

from pathlib import Path
from functools import wraps
from unittest.mock import patch
from flask import Flask, jsonify, request, session
from core.integration_web import register_integration_routes


class IntegrationWebTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.model = self.root / "generative" / "model.pt"
        self.model.parent.mkdir()
        self.model.write_bytes(b"test checkpoint")

        patches = [
            patch("core.integration_web.DATA_DIR", self.root),
            patch("core.integration_web.EthicsEngine"),
            patch("core.integration_web.IntelligenceIntegration")
        ]

        for item in patches:
            self.addCleanup(item.stop)

        patches[0].start()
        self.ethics = patches[1].start().return_value
        self.engine = patches[2].start().return_value

        self.ethics.is_shutdown.return_value = False
        self.ethics.detect_private_information.return_value = False

        self.engine.respond.return_value = {
            "status": "INTEGRATED",
            "neural_generation": {"text": "Test neural response"},
            "language_response": "Test language response",
            "conversational_memories": [],
            "knowledge_graph": [],
            "symbolic_reasoning": {},
            "problem_solving": None,
            "integration": {
                "external_ai_used": False,
                "human_review_required": True
            },
            "limitations": []
        }

        # Updated coordinated response fixture.
        report = self.engine.respond.return_value

        report.update({
            "final_response": report["language_response"],
            "scientific_answer_available": False,
            "evidence_pipeline_used": False,
            "experimental_neural_output": True,

            "unified_evidence": {
                "status": "COORDINATED",
                "communication_path": "GENERAL",
                "answer": report["language_response"],
                "response_release_allowed": True,
                "evidence_pipeline_used": False,
                "validation_passed": None,
                "scientific_answer_available": False,
                "claims": [],
                "references": [],
                "independently_verified": False,
                "external_ai_used": False,
                "network_access_performed": False,
                "automatic_training": False,
                "automatic_storage": False,
                "human_review_required": True
            }
        })

        report["integration"].update({
            "unified_evidence_used": True,
            "scientific_output_separated": True,
            "automatic_storage": False
        })

        self.app = Flask(
            __name__,
            template_folder=str(
                Path(__file__).resolve().parent / "templates"
            )
        )

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="temporary-test-key"
        )

        self.lock = threading.Lock()

        def authenticated(function):
            @wraps(function)
            def wrapper(*args, **kwargs):
                if not session.get("authenticated"):
                    return jsonify({
                        "status": "UNAUTHORIZED"
                    }), 401

                if request.method == "POST":
                    if request.headers.get(
                        "X-CSRF-Token"
                    ) != session.get("csrf"):
                        return jsonify({
                            "status": "CSRF_ERROR"
                        }), 403

                return function(*args, **kwargs)

            return wrapper

        register_integration_routes(
            self.app,
            authenticated,
            self.lock
        )

        self.client = self.app.test_client()

        with self.client.session_transaction() as s:
            s["authenticated"] = True
            s["csrf"] = "test-token"

    def post(self, **overrides):
        data = {
            "prompt": "Explain clean energy",
            "count": 20,
            "temperature": 0.5,
            "include_problem_solving": False
        }

        data.update(overrides)

        return self.client.post(
            "/api/integration/respond",
            json=data,
            headers={"X-CSRF-Token": "test-token"}
        )

    def test_01_dashboard(self):
        response = self.client.get("/integration")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"AEGIS AI", response.data)

    def test_02_authentication(self):
        client = self.app.test_client()
        self.assertEqual(
            client.get("/integration").status_code, 401
        )

    def test_03_api_authentication(self):
        client = self.app.test_client()
        self.assertEqual(
            client.get("/api/integration/status").status_code,
            401
        )

    def test_04_csrf(self):
        response = self.client.post(
            "/api/integration/respond",
            json={"prompt": "Test question"}
        )
        self.assertEqual(response.status_code, 403)

    def test_05_status(self):
        result = self.client.get(
            "/api/integration/status"
        ).get_json()

        self.assertTrue(result["checkpoint_available"])
        self.assertFalse(result["external_ai_used"])

    def test_06_integrated_response(self):
        response = self.post()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["status"], "INTEGRATED"
        )

    def test_07_empty_prompt(self):
        self.assertEqual(self.post(prompt="").status_code, 400)

    def test_08_long_prompt(self):
        self.assertEqual(
            self.post(prompt="x" * 501).status_code, 400
        )

    def test_09_invalid_token_count(self):
        self.assertEqual(self.post(count=81).status_code, 400)

    def test_10_boolean_token_count(self):
        self.assertEqual(self.post(count=True).status_code, 400)

    def test_11_invalid_temperature(self):
        self.assertEqual(
            self.post(temperature=3).status_code, 400
        )

    def test_12_invalid_problem_setting(self):
        self.assertEqual(
            self.post(include_problem_solving="yes").status_code,
            400
        )

    def test_13_problem_solving(self):
        response = self.post(include_problem_solving=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            self.engine.respond.call_args.kwargs[
                "include_problem_solving"
            ]
        )

    def test_14_shutdown(self):
        self.ethics.is_shutdown.return_value = True
        self.assertEqual(
            self.post().get_json()["status"], "STOPPED"
        )
        self.engine.respond.assert_not_called()

    def test_15_private_information(self):
        self.ethics.detect_private_information.return_value = True
        self.assertEqual(
            self.post().get_json()["status"],
            "PRIVATE_INFORMATION"
        )
        self.engine.respond.assert_not_called()

    def test_16_busy_operation(self):
        self.lock.acquire()
        try:
            self.assertEqual(
                self.post().get_json()["status"], "BUSY"
            )
        finally:
            self.lock.release()

    def test_17_missing_checkpoint(self):
        self.model.unlink()
        self.assertEqual(
            self.post().get_json()["status"],
            "MODEL_UNAVAILABLE"
        )

    def test_18_engine_error(self):
        self.engine.respond.side_effect = RuntimeError("Test error")
        self.assertEqual(self.post().status_code, 500)
        self.assertFalse(self.lock.locked())

    def test_19_lock_released(self):
        self.post()
        self.assertFalse(self.lock.locked())

    def test_20_human_review(self):
        result = self.post().get_json()
        self.assertTrue(
            result["integration"]["human_review_required"]
        )
        self.assertFalse(
            result["integration"]["external_ai_used"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
