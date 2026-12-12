import tempfile

from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from unittest.mock import patch
from functools import wraps

from flask import Flask, session, request, jsonify

from core.ethics import EthicsEngine
from core.neural_web import register_neural_routes


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)

        with patch(
            "core.neural_training.MODEL_FILE",
            root / "model.json"
        ), patch(
            "core.neural_training.HISTORY_FILE",
            root / "history.json"
        ), patch(
            "core.ethics.DATA_DIR",
            root
        ):
            app = Flask(
                __name__,
                template_folder=str(
                    Path("templates").resolve()
                )
            )

            app.secret_key = "isolated-test-key"
            app.testing = True

            ethics = EthicsEngine()

            aegis = SimpleNamespace(
                ethics=ethics
            )

            def authenticated(function):
                @wraps(function)
                def wrapped(*args, **kwargs):
                    if not session.get("authenticated"):
                        return jsonify({
                            "error": "Unauthorized"
                        }), 401

                    if request.method == "POST":
                        if request.headers.get(
                            "X-CSRF-Token"
                        ) != session.get("csrf"):
                            return jsonify({
                                "error": "Invalid CSRF"
                            }), 403

                    return function(*args, **kwargs)

                return wrapped

            register_neural_routes(
                app,
                authenticated,
                Lock(),
                aegis
            )

            client = app.test_client()

            assert client.get(
                "/api/neural/status"
            ).status_code == 401

            print("1. Authentication: PASSED")

            with client.session_transaction() as s:
                s["authenticated"] = True
                s["csrf"] = "test-token"

            headers = {
                "X-CSRF-Token": "test-token"
            }

            response = client.get("/neural")

            assert response.status_code == 200
            print("2. Dashboard page: PASSED")

            status = client.get(
                "/api/neural/status"
            ).get_json()

            assert status["parameters"] == 163
            print("3. Neural status: PASSED")

            model = client.get(
                "/api/neural/weights"
            ).get_json()

            assert model["architecture"] == [8,10,6,1]
            assert model["read_only"] is True
            print("4. Neural weights: PASSED")

            response = client.post(
                "/api/neural/train",
                json={"epochs": 10}
            )

            assert response.status_code == 403
            print("5. CSRF protection: PASSED")

            response = client.post(
                "/api/neural/train",
                json={"epochs": 10},
                headers=headers
            )

            assert response.status_code == 400
            print("6. Training authorization: PASSED")

            response = client.post(
                "/api/neural/train",
                json={
                    "epochs": 999999,
                    "confirm": True
                },
                headers=headers
            )

            assert response.status_code == 400
            print("7. Training limits: PASSED")

            response = client.post(
                "/api/neural/predict",
                json={"inputs": [0,1]},
                headers=headers
            )

            assert response.status_code == 400
            print("8. Input validation: PASSED")

            response = client.post(
                "/api/neural/predict",
                json={
                    "inputs": [0,1,0,0,0,0,0,0]
                },
                headers=headers
            )

            assert response.status_code == 200

            prediction = response.get_json()

            assert 0 <= prediction["prediction"] <= 1
            print("9. Neural prediction: PASSED")

            ethics.emergency_shutdown()

            response = client.post(
                "/api/neural/train",
                json={
                    "epochs": 10,
                    "confirm": True
                },
                headers=headers
            )

            assert response.status_code == 409
            print("10. Emergency shutdown: PASSED")

            print("=" * 50)
            print("ALL NEURAL WEBSITE TESTS PASSED")
            print("=" * 50)


if __name__ == "__main__":
    main()
