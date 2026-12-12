import tempfile
import threading

from pathlib import Path
from unittest.mock import patch
from functools import wraps

from flask import (
    Flask,
    jsonify,
    request,
    session
)

from core.knowledge_graph import KnowledgeGraph
from core.graph_web import register_graph_routes
from core.ethics import EthicsEngine


def main():

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder)

        with patch(
            "core.knowledge_graph.DATABASE",
            root / "graph.db"
        ), patch(
            "core.ethics.DATA_DIR",
            root
        ):

            graph = KnowledgeGraph()

            def add(
                subject,
                relation,
                target,
                confidence=0.9,
                negative=False
            ):

                return graph.add_relationship(
                    subject,
                    relation,
                    target,
                    "test evidence",
                    confidence,
                    negative,
                    operator_enabled=True
                )

            assert graph.status()["concepts"] == 0

            print("1. Initialization: PASSED")

            assert graph.add_relationship(
                "solar energy",
                "is_a",
                "renewable energy"
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("2. Authorization: PASSED")

            first = add(
                "solar energy",
                "is_a",
                "renewable energy"
            )

            assert first["status"] == "STORED"

            print("3. Relationship storage: PASSED")

            add(
                "renewable energy",
                "is_a",
                "energy source"
            )

            assert graph.status()["concepts"] == 3

            print("4. Concept organization: PASSED")

            assert KnowledgeGraph().status()[
                "relationships"
            ] == 2

            print("5. Persistence: PASSED")

            assert add(
                "solar energy",
                "is_a",
                "renewable energy"
            )["status"] == "DUPLICATE"

            print("6. Duplicate protection: PASSED")

            assert graph.search("solar")

            print("7. Knowledge search: PASSED")

            assert graph.search("volcanoes") == []

            print("8. Irrelevant search exclusion: PASSED")

            assert graph.neighbors(
                "renewable energy"
            )

            print("9. Neighbor exploration: PASSED")

            path = graph.find_path(
                "solar energy",
                "energy source"
            )

            assert path["status"] == "FOUND"
            assert path["distance"] == 2

            print("10. Multi-step path: PASSED")

            assert graph.find_path(
                "solar energy",
                "volcano"
            )["status"] == "NOT_FOUND"

            print("11. Missing path handling: PASSED")

            conclusions = graph.infer()

            match = next(
                item for item in conclusions
                if item["subject"] == "solar energy"
                and item["relation"] == "is_a"
                and item["object"] == "energy source"
            )

            print("12. Classification inference: PASSED")

            assert abs(
                match["confidence"] - 0.855
            ) < 0.0001

            print("13. Confidence propagation: PASSED")

            assert len(match["evidence"]) == 2

            print("14. Evidence tracking: PASSED")

            add(
                "renewable energy",
                "has_property",
                "renewable"
            )

            assert any(
                item["subject"] == "solar energy"
                and item["object"] == "renewable"
                and item["relation"] == "has_property"
                for item in graph.infer()
            )

            print("15. Property inheritance: PASSED")

            add(
                "solar energy",
                "is_a",
                "renewable energy",
                negative=True
            )

            assert graph.contradictions()

            print("16. Contradiction detection: PASSED")

            assert not any(
                item["subject"] == "solar energy"
                for item in graph.infer()
            )

            print("17. Disputed premise exclusion: PASSED")

            add(
                "hydrogen",
                "related_to",
                "energy storage"
            )

            add(
                "energy storage",
                "related_to",
                "electricity"
            )

            hypotheses = graph.discover_relationships()

            assert any(
                item["subject"] == "hydrogen"
                and item["object"] == "electricity"
                and item["status"] == "UNTESTED"
                for item in hypotheses
            )

            print("18. Relationship discovery: PASSED")

            assert not any(
                item["subject"] == "hydrogen"
                and item["object"] == "electricity"
                for item in graph.relationships()
            )

            print("19. No automatic hypothesis storage: PASSED")

            try:

                add("a", "invalid", "b")

                raise AssertionError(
                    "Invalid relationship accepted"
                )

            except ValueError:
                pass

            print("20. Relationship validation: PASSED")

            try:

                add("a", "is_a", "b", confidence=2)

                raise AssertionError(
                    "Invalid confidence accepted"
                )

            except ValueError:
                pass

            print("21. Confidence validation: PASSED")

            try:

                add(
                    "test@example.com",
                    "related_to",
                    "contact"
                )

                raise AssertionError(
                    "Private information accepted"
                )

            except ValueError:
                pass

            print("22. Privacy filtering: PASSED")

            assert graph.graph_data()["nodes"]

            print("23. Visualization data: PASSED")

            assert graph.delete_relationship(
                first["id"]
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("24. Deletion authorization: PASSED")

            assert graph.delete_relationship(
                first["id"],
                operator_enabled=True
            )["status"] == "DELETED"

            print("25. Relationship deletion: PASSED")

            ethics = EthicsEngine()

            ethics.emergency_shutdown()

            assert add(
                "test",
                "is_a",
                "example"
            )["status"] == "STOPPED"

            assert graph.infer() == []

            print("26. Emergency shutdown: PASSED")

            ethics.operator_resume()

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

            def chat():

                return jsonify({
                    "status": "RESPONDED",
                    "response": "Knowledge response.",
                    "intent": "research"
                })

            for index, url in enumerate((
                "/api/communicate",
                "/api/language/chat",
                "/api/conversation/chat"
            )):

                app.add_url_rule(
                    url,
                    endpoint="chat_" + str(index),
                    view_func=authenticated(chat),
                    methods=["POST"]
                )

            register_graph_routes(
                app,
                authenticated,
                threading.Lock()
            )

            client = app.test_client()

            assert client.get(
                "/api/graph/status"
            ).status_code == 401

            print("27. Website authentication: PASSED")

            with client.session_transaction() as s:

                s["authenticated"] = True
                s["csrf"] = "test-token"

            headers = {
                "X-CSRF-Token": "test-token"
            }

            assert client.get(
                "/graph"
            ).status_code == 200

            print("28. Website dashboard: PASSED")

            assert client.post(
                "/api/graph/add",
                json={}
            ).status_code == 403

            print("29. CSRF protection: PASSED")

            for url in (
                "/api/communicate",
                "/api/language/chat",
                "/api/conversation/chat"
            ):

                result = client.post(
                    url,
                    json={
                        "message": "hydrogen"
                    },
                    headers=headers
                ).get_json()

                assert result[
                    "graph_knowledge_used"
                ]

                assert "hydrogen" in result[
                    "response"
                ]

            print("30. Language integration: PASSED")

            print("=" * 55)
            print("ALL 30 KNOWLEDGE GRAPH TESTS PASSED")
            print("=" * 55)


if __name__ == "__main__":
    main()
