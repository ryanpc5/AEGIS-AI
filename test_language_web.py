import tempfile
import threading

from pathlib import Path
from functools import wraps
from unittest.mock import patch

from flask import (
    Flask,
    jsonify,
    request,
    session
)

from core.language_web import register_language_routes
from core.ethics import EthicsEngine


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
            "core.vocabulary.VOCABULARY_FILE",
            root / "vocabulary.json"
        ), patch(
            "core.language_neural.EXAMPLES_FILE",
            root / "examples.json"
        ), patch(
            "core.language_neural.MODEL_FILE",
            root / "model.json"
        ):

            app = Flask(__name__)

            app.secret_key = "isolated-test-key"
            app.testing = True

            def authenticated(function):

                @wraps(function)
                def wrapped(*args, **kwargs):

                    if not session.get(
                        "authenticated"
                    ):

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

            @app.post("/api/communicate")
            @authenticated
            def old_communication():

                return jsonify({
                    "status": "OLD_ENGINE"
                })

            lock = threading.Lock()

            register_language_routes(
                app,
                authenticated,
                lock,
                None
            )

            client = app.test_client()

            assert client.get(
                "/api/language/status"
            ).status_code == 401

            print("1. Authentication: PASSED")

            with client.session_transaction() as s:

                s["authenticated"] = True
                s["csrf"] = "test-token"

            headers = {
                "X-CSRF-Token": "test-token"
            }

            def post(url, data):

                return client.post(
                    url,
                    json=data,
                    headers=headers
                )

            assert client.get(
                "/language"
            ).status_code == 200

            print("2. Language dashboard: PASSED")

            result = client.get(
                "/api/language/status"
            ).get_json()

            assert result["parameters"] == 2827

            print("3. Neural parameters: PASSED")

            assert result["intent_count"] == 11

            print("4. Intent categories: PASSED")

            assert client.post(
                "/api/language/chat",
                json={"message": "Hello"}
            ).status_code == 403

            print("5. CSRF protection: PASSED")

            result = post(
                "/api/language/chat",
                {"message": "Hello"}
            ).get_json()

            assert result["intent"] == "greeting"

            print("6. Live communication: PASSED")

            result = post(
                "/api/communicate",
                {"message": "Who are you?"}
            ).get_json()

            assert result["intent"] == "identity"

            print("7. Existing communication upgrade: PASSED")

            result = post(
                "/api/language/chat",
                {"message": "What is solar energy?"}
            ).get_json()

            assert result["topic"] == "Clean energy"

            print("8. Semantic recognition: PASSED")

            result = post(
                "/api/language/chat",
                {"message": "Tell me more"}
            ).get_json()

            assert result["context_used"]

            print("9. Conversation context: PASSED")

            result = post(
                "/api/language/context/clear",
                {}
            ).get_json()

            assert result["status"] == "CLEARED"

            with client.session_transaction() as s:

                assert "language_topic" not in s

            print("10. Context clearing: PASSED")

            result = post(
                "/api/language/analyze",
                {"message": "Explain renewable energy"}
            ).get_json()

            assert result["status"] == "ANALYZED"

            print("11. Sentence analysis: PASSED")

            assert post(
                "/api/language/chat",
                {"message": ""}
            ).status_code == 400

            print("12. Message validation: PASSED")

            result = post(
                "/api/language/chat",
                {
                    "message":
                        "My email is test@example.com"
                }
            ).get_json()

            assert result["status"] == (
                "PRIVATE_INFORMATION"
            )

            print("13. Private information filter: PASSED")

            assert post(
                "/api/language/vocabulary/learn",
                {"text": "solar energy"}
            ).status_code == 400

            print("14. Vocabulary confirmation: PASSED")

            result = post(
                "/api/language/vocabulary/learn",
                {
                    "text": "solar energy",
                    "confirm": True
                }
            ).get_json()

            assert result["status"] == "LEARNED"

            print("15. Vocabulary learning: PASSED")

            result = client.get(
                "/api/language/vocabulary"
            ).get_json()

            assert result["vocabulary_size"] == 2

            print("16. Vocabulary persistence: PASSED")

            result = post(
                "/api/language/example",
                {
                    "text": "Hello AEGIS",
                    "intent": "greeting",
                    "confirm": True
                }
            ).get_json()

            assert result["status"] == "RECORDED"

            print("17. Reviewed example storage: PASSED")

            assert post(
                "/api/language/example",
                {
                    "text": "Hello",
                    "intent": "invalid",
                    "confirm": True
                }
            ).status_code == 400

            print("18. Intent validation: PASSED")

            result = post(
                "/api/language/train",
                {
                    "epochs": 100,
                    "confirm": True
                }
            )

            assert result.status_code == 409

            assert result.get_json()["status"] == (
                "INSUFFICIENT_EXAMPLES"
            )

            print("19. Premature training blocked: PASSED")

            assert post(
                "/api/language/train",
                {
                    "epochs": 999999,
                    "confirm": True
                }
            ).status_code == 400

            print("20. Training resource limits: PASSED")

            result = post(
                "/api/language/predict",
                {"text": "Hello"}
            ).get_json()

            assert result["status"] == "UNTRAINED"

            print("21. Untrained model handling: PASSED")

            lock.acquire()

            try:

                assert post(
                    "/api/language/chat",
                    {"message": "Hello"}
                ).status_code == 409

            finally:

                lock.release()

            print("22. Concurrent operation protection: PASSED")

            EthicsEngine().emergency_shutdown()

            assert post(
                "/api/language/chat",
                {"message": "Hello"}
            ).status_code == 409

            assert post(
                "/api/communicate",
                {"message": "Hello"}
            ).status_code == 409

            print("23. Emergency shutdown: PASSED")

            EthicsEngine().operator_resume()

            result = post(
                "/api/language/chat",
                {"message": "Hello"}
            ).get_json()

            assert result["status"] == "RESPONDED"

            print("24. Intelligence resumption: PASSED")

            print("=" * 55)

            print(
                "ALL LANGUAGE WEBSITE TESTS PASSED"
            )

            print("=" * 55)


if __name__ == "__main__":
    main()
