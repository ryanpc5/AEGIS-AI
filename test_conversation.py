import tempfile
import threading

from pathlib import Path
from unittest.mock import patch
from functools import wraps

from flask import Flask, jsonify, request, session

from core.conversation_memory import ConversationMemory
from core.memory_language import MemoryLanguage
from core.conversation_web import register_conversation_routes
from core.ethics import EthicsEngine


def main():

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder)

        with patch(
            "core.conversation_memory.DATABASE",
            root / "conversation.db"
        ), patch(
            "core.ethics.DATA_DIR", root
        ), patch(
            "core.memory.DATA_DIR", root
        ), patch(
            "core.memory.KNOWLEDGE_FILE",
            root / "knowledge.json"
        ), patch(
            "core.learning.LEARNING_FILE",
            root / "learning.json"
        ):

            memory = ConversationMemory()

            assert memory.status()[
                "total_memories"
            ] == 0

            print("1. Database initialization: PASSED")

            assert memory.remember(
                "preference",
                "Energy",
                "Interested in solar energy"
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("2. Memory authorization: PASSED")

            result = memory.remember(
                "preference",
                "Energy",
                "Interested in solar energy",
                0.9,
                operator_enabled=True
            )

            assert result["status"] == "REMEMBERED"

            memory_id = result["id"]

            print("3. Memory storage: PASSED")

            assert ConversationMemory().status()[
                "total_memories"
            ] == 1

            print("4. Persistent storage: PASSED")

            assert memory.remember(
                "preference",
                "Energy",
                "Interested in solar energy",
                operator_enabled=True
            )["status"] == "DUPLICATE"

            print("5. Duplicate protection: PASSED")

            assert memory.recall(
                "solar energy"
            )[0]["id"] == memory_id

            print("6. Relevant memory retrieval: PASSED")

            assert memory.recall(
                "volcanoes"
            ) == []

            print("7. Irrelevant memory exclusion: PASSED")

            assert 0 <= memory.recall(
                "solar"
            )[0]["score"] <= 1

            print("8. Retrieval scoring: PASSED")

            try:

                memory.remember(
                    "invalid",
                    "Test",
                    "Test information",
                    operator_enabled=True
                )

                raise AssertionError(
                    "Invalid category accepted"
                )

            except ValueError:
                pass

            print("9. Category validation: PASSED")

            try:

                memory.remember(
                    "episodic",
                    "Contact",
                    "Email: test@example.com",
                    operator_enabled=True
                )

                raise AssertionError(
                    "Private information accepted"
                )

            except ValueError:
                pass

            print("10. Private information filter: PASSED")

            result = MemoryLanguage().respond(
                "What are my preferences?"
            )

            assert "solar energy" in result["response"]

            assert result["long_term_memory_used"]

            print("11. Language memory integration: PASSED")

            before = memory.status()["total_memories"]

            MemoryLanguage().respond("Hello")

            assert memory.status()[
                "total_memories"
            ] == before

            print("12. No automatic storage: PASSED")

            assert memory.correct(
                memory_id,
                "Interested in hydrogen energy",
                operator_enabled=True
            )["status"] == "CORRECTED"

            print("13. Memory correction: PASSED")

            assert memory.recall("hydrogen")

            print("14. Corrected memory retrieval: PASSED")

            assert memory.forget(
                memory_id
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("15. Deletion authorization: PASSED")

            assert memory.forget(
                memory_id,
                operator_enabled=True
            )["status"] == "DELETED"

            assert memory.status()[
                "total_memories"
            ] == 0

            print("16. Memory deletion: PASSED")

            assert memory.clear(
                "yes",
                operator_enabled=True
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("17. Bulk deletion protection: PASSED")

            ethics = EthicsEngine()

            ethics.emergency_shutdown()

            assert memory.remember(
                "semantic",
                "Energy",
                "Solar energy",
                operator_enabled=True
            )["status"] == "STOPPED"

            assert memory.recall("energy") == []

            assert MemoryLanguage().respond(
                "Hello"
            )["status"] == "STOPPED"

            print("18. Emergency shutdown: PASSED")

            ethics.operator_resume()

            assert MemoryLanguage().respond(
                "Hello"
            )["status"] == "RESPONDED"

            print("19. Resume operations: PASSED")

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

            @app.post("/api/communicate")
            def old_chat():

                return jsonify({"status": "OLD"})

            @app.post("/api/language/chat")
            def old_language():

                return jsonify({"status": "OLD"})

            register_conversation_routes(
                app,
                authenticated,
                threading.Lock()
            )

            client = app.test_client()

            assert client.get(
                "/api/conversation/status"
            ).status_code == 401

            print("20. Website authentication: PASSED")

            with client.session_transaction() as s:

                s["authenticated"] = True
                s["csrf"] = "test-token"

            headers = {
                "X-CSRF-Token": "test-token"
            }

            assert client.get(
                "/conversation"
            ).status_code == 200

            print("21. Memory dashboard: PASSED")

            assert client.post(
                "/api/conversation/save",
                json={}
            ).status_code == 403

            print("22. CSRF protection: PASSED")

            data = {
                "category": "preference",
                "topic": "Energy",
                "content": "Interested in hydrogen energy",
                "importance": 0.8,
                "confirm": True
            }

            result = client.post(
                "/api/conversation/save",
                json=data,
                headers=headers
            ).get_json()

            assert result["status"] == "REMEMBERED"

            print("23. Website memory storage: PASSED")

            for url in (
                "/api/communicate",
                "/api/language/chat",
                "/api/conversation/chat"
            ):

                result = client.post(
                    url,
                    json={
                        "message":
                            "What are my preferences?"
                    },
                    headers=headers
                ).get_json()

                assert result[
                    "long_term_memory_used"
                ]

                assert "hydrogen" in result[
                    "response"
                ]

            print("24. All communication upgrades: PASSED")

            result = client.post(
                "/api/conversation/clear",
                json={
                    "confirm": True,
                    "confirmation":
                        "DELETE ALL MEMORIES"
                },
                headers=headers
            ).get_json()

            assert result["status"] == "CLEARED"

            assert memory.status()[
                "total_memories"
            ] == 0

            print("25. Confirmed bulk deletion: PASSED")

            print("=" * 55)

            print(
                "ALL CONVERSATIONAL MEMORY TESTS PASSED"
            )

            print("=" * 55)


if __name__ == "__main__":
    main()
