import os
import tempfile

from pathlib import Path
from unittest.mock import patch

os.environ["AEGIS_PASSWORD"] = "temporary-test-password-123"
os.environ["AEGIS_SECRET_KEY"] = "a" * 64

with tempfile.TemporaryDirectory() as directory:

    folder = Path(directory)

    with patch(
        "core.memory.DATA_DIR", folder
    ), patch(
        "core.memory.KNOWLEDGE_FILE",
        folder / "knowledge.json"
    ), patch(
        "core.learning.LEARNING_FILE",
        folder / "learning_history.json"
    ), patch(
        "core.ethics.DATA_DIR", folder
    ), patch(
        "core.autonomy.DATA_DIR", folder
    ):

        from app import app, aegis

        app.config["TESTING"] = True
        client = app.test_client()
        base = "https://localhost"

        print("=" * 50)
        print("AEGIS WEBSITE SYSTEM TEST")
        print("=" * 50)

        def get(path):
            return client.get(path, base_url=base)

        def post(path, data):
            return client.post(
                path,
                json=data,
                headers=headers,
                base_url=base
            )

        assert get("/api/status").status_code == 401
        print("1. Unauthenticated API blocked: PASSED")

        assert get("/").status_code == 302
        print("2. Private dashboard redirect: PASSED")

        assert get("/login").status_code == 200

        with client.session_transaction() as s:
            token = s["login_csrf"]

        response = client.post(
            "/login",
            data={
                "password": "incorrect",
                "csrf": token
            },
            base_url=base
        )

        assert response.status_code == 200
        assert get("/api/status").status_code == 401
        print("3. Incorrect password rejected: PASSED")

        response = client.post(
            "/login",
            data={
                "password": "temporary-test-password-123",
                "csrf": token
            },
            base_url=base
        )

        assert response.status_code == 302

        with client.session_transaction() as s:
            headers = {
                "X-CSRF-Token": s["csrf"]
            }

        print("4. Operator authentication: PASSED")

        assert get("/").status_code == 200
        print("5. Dashboard rendering: PASSED")

        response = get("/api/status")
        assert response.status_code == 200
        assert "performance" in response.json
        print("6. Live system status: PASSED")

        response = client.post(
            "/api/shutdown",
            json={},
            base_url=base
        )

        assert response.status_code == 403
        print("7. CSRF protection: PASSED")

        assert get("/api/memory").status_code == 200
        print("8. Knowledge explorer: PASSED")

        assert get("/api/learning").status_code == 200
        print("9. Learning analytics: PASSED")

        response = post(
            "/api/communicate",
            {"message": "Analyze clean energy"}
        )

        assert response.status_code == 200
        assert "reasoning" in response.json
        print("10. Reasoning communication: PASSED")

        response = get("/api/source/Reasoning")
        assert response.status_code == 200
        assert response.json["read_only"] is True
        print("11. Read-only source explorer: PASSED")

        assert get("/api/source/unknown").status_code == 404
        print("12. Source allowlist: PASSED")

        response = post(
            "/api/research/plan",
            {"topic": "Education"}
        )

        assert response.json["status"] == "PROPOSED"
        print("13. Research planning: PASSED")

        response = post(
            "/api/research/fetch",
            {
                "topic": "Education",
                "url": "https://www.unicef.org/education"
            }
        )

        assert response.status_code == 400
        print("14. Research confirmation required: PASSED")

        response = post(
            "/api/autonomy/start",
            {"cycles": 100, "confirm": True}
        )

        assert response.status_code == 400
        print("15. Autonomy cycle limits: PASSED")

        response = post("/api/shutdown", {})

        assert response.json["status"] == "STOPPED"
        assert aegis.ethics.is_shutdown()
        print("16. Emergency shutdown: PASSED")

        response = post(
            "/api/autonomy/start",
            {"cycles": 1, "confirm": True}
        )

        assert response.status_code == 423
        print("17. Shutdown blocks autonomy: PASSED")

        response = post(
            "/api/resume",
            {"confirm": True}
        )

        assert response.json["status"] == "READY"
        assert not aegis.ethics.is_shutdown()
        print("18. Authorized resume: PASSED")

        assert post("/api/logout", {}).status_code == 200
        assert get("/api/status").status_code == 401
        print("19. Logout protection: PASSED")

        print("=" * 50)
        print("ALL AEGIS WEBSITE TESTS PASSED")
        print("=" * 50)
