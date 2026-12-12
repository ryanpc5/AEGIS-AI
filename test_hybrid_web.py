import tempfile
import threading

from pathlib import Path
from functools import wraps
from unittest.mock import patch

from flask import (
    Flask,
    request,
    session,
    jsonify
)

from core.hybrid_web import register_hybrid_routes
from core.ethics import EthicsEngine
from config import RESEARCH_TOPICS


def main():

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder)

        with patch(
            "core.memory.DATA_DIR", root
        ), patch(
            "core.memory.KNOWLEDGE_FILE",
            root / "knowledge.json"
        ), patch(
            "core.learning.LEARNING_FILE",
            root / "learning.json"
        ), patch(
            "core.ethics.DATA_DIR", root
        ), patch(
            "core.hybrid.MODEL_FILE",
            root / "model.json"
        ), patch(
            "core.hybrid.EXAMPLES_FILE",
            root / "examples.json"
        ), patch(
            "core.hybrid.HISTORY_FILE",
            root / "history.json"
        ):

            app = Flask(__name__)
            app.secret_key = "isolated-test-key"
            app.testing = True

            def authenticated(function):

                @wraps(function)
                def wrapped(*args, **kwargs):

                    if not session.get("authenticated"):
                        return jsonify({
                            "status": "UNAUTHORIZED"
                        }), 401

                    if (
                        request.method == "POST"
                        and request.headers.get(
                            "X-CSRF-Token"
                        ) != session.get("csrf")
                    ):
                        return jsonify({
                            "status": "INVALID_CSRF"
                        }), 403

                    return function(*args, **kwargs)

                return wrapped

            lock = threading.Lock()

            register_hybrid_routes(
                app,
                authenticated,
                lock,
                None
            )

            client = app.test_client()

            assert client.get(
                "/api/hybrid/status"
            ).status_code == 401

            print("1. Authentication: PASSED")

            with client.session_transaction() as s:
                s["authenticated"] = True
                s["csrf"] = "test-token"

            headers = {
                "X-CSRF-Token": "test-token"
            }

            assert client.get(
                "/hybrid"
            ).status_code == 200

            print("2. Dashboard page: PASSED")

            result = client.get(
                "/api/hybrid/status"
            ).get_json()

            assert result["parameters"] == 289

            print("3. System status: PASSED")

            topic = RESEARCH_TOPICS[0]

            assert client.post(
                "/api/hybrid/analyze",
                json={"topic": topic}
            ).status_code == 403

            print("4. CSRF protection: PASSED")

            assert client.post(
                "/api/hybrid/analyze",
                json={"topic": "invalid"},
                headers=headers
            ).status_code == 400

            print("5. Topic validation: PASSED")

            result = client.post(
                "/api/hybrid/analyze",
                json={"topic": topic},
                headers=headers
            ).get_json()

            assert result["status"] == "ANALYZED"
            assert len(result["features"]) == 8

            print("6. Feature analysis: PASSED")

            result = client.get(
                "/api/hybrid/rank"
            ).get_json()

            assert len(
                result["recommendations"]
            ) == len(RESEARCH_TOPICS)

            print("7. Research rankings: PASSED")

            assert client.post(
                "/api/hybrid/feedback",
                json={
                    "topic": topic,
                    "useful": True
                },
                headers=headers
            ).status_code == 400

            print("8. Feedback confirmation: PASSED")

            result = client.post(
                "/api/hybrid/feedback",
                json={
                    "topic": topic,
                    "useful": True,
                    "confirm": True
                },
                headers=headers
            ).get_json()

            assert result["status"] == "RECORDED"

            print("9. Feedback storage: PASSED")

            result = client.get(
                "/api/hybrid/status"
            ).get_json()

            assert result["training_readiness"][
                "total_examples"
            ] == 1

            print("10. Training readiness: PASSED")

            result = client.post(
                "/api/hybrid/train",
                json={
                    "epochs": 1000,
                    "confirm": True
                },
                headers=headers
            )

            assert result.status_code == 409

            assert result.get_json()["status"] == (
                "INSUFFICIENT_EXAMPLES"
            )

            print("11. Premature training blocked: PASSED")

            assert client.post(
                "/api/hybrid/train",
                json={
                    "epochs": 999999,
                    "confirm": True
                },
                headers=headers
            ).status_code == 400

            print("12. Training limits: PASSED")

            assert client.get(
                "/api/hybrid/history"
            ).get_json()["history"] == []

            print("13. Training history: PASSED")

            lock.acquire()

            try:

                assert client.get(
                    "/api/hybrid/rank"
                ).status_code == 409

            finally:
                lock.release()

            print("14. Concurrent operation protection: PASSED")

            EthicsEngine().emergency_shutdown()

            assert client.post(
                "/api/hybrid/analyze",
                json={"topic": topic},
                headers=headers
            ).status_code == 409

            print("15. Emergency shutdown: PASSED")

            print("=" * 50)
            print("ALL HYBRID WEBSITE TESTS PASSED")
            print("=" * 50)


if __name__ == "__main__":
    main()
