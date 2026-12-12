import tempfile

from pathlib import Path
from unittest.mock import patch

from core.autonomy import AutonomyEngine


with tempfile.TemporaryDirectory() as directory:

    folder = Path(directory)

    with patch(
        "core.memory.DATA_DIR",
        folder
    ), patch(
        "core.memory.KNOWLEDGE_FILE",
        folder / "knowledge.json"
    ), patch(
        "core.learning.LEARNING_FILE",
        folder / "learning_history.json"
    ), patch(
        "core.ethics.DATA_DIR",
        folder
    ), patch(
        "core.autonomy.DATA_DIR",
        folder
    ), patch(
        "core.autonomy.AUTONOMY_CYCLE_INTERVAL",
        0
    ):

        aegis = AutonomyEngine()

        print("=" * 50)
        print("AEGIS AUTONOMOUS INTELLIGENCE TEST")
        print("=" * 50)

        # TEST 1: Objective evaluation

        objectives = aegis.evaluate_objectives()

        assert len(objectives) == 9

        print("Objective evaluation: PASSED")

        # TEST 2: Priority sorting

        scores = [
            item["priority"]
            for item in objectives
        ]

        assert scores == sorted(
            scores,
            reverse=True
        )

        print("Priority calculation: PASSED")

        # TEST 3: Independent objective selection

        objective = aegis.select_objective()

        assert objective is not None

        print("Objective selection: PASSED")

        # TEST 4: Disabled by default

        result = aegis.run_session()

        assert result["status"] == "DISABLED"

        print("Operator authorization: PASSED")

        # TEST 5: Session limits

        result = aegis.run_session(
            cycles=100,
            operator_enabled=True
        )

        assert result["status"] == "INVALID_LIMIT"

        print("Session resource limits: PASSED")

        # TEST 6: Research planning

        plan = aegis.create_research_plan(
            objective["topic"]
        )

        assert plan["status"] == "PROPOSED"

        assert plan[
            "human_approval_required"
        ] is True

        assert plan[
            "network_access_performed"
        ] is False

        print("Research planning: PASSED")

        # TEST 7: Unauthorized internet retrieval

        result = aegis.execute_approved_research(
            "Human health",
            "https://www.who.int/health-topics",
            None
        )

        assert result["status"] == "REVIEW_REQUIRED"

        print("Research authorization: PASSED")

        # TEST 8: Complete intelligence cycle

        result = aegis.run_session(
            cycles=1,
            operator_enabled=True
        )

        assert result["status"] == "COMPLETED", result

        assert result["completed_cycles"] == 1

        print("Intelligence cycle: PASSED")

        # TEST 9: Multiple intelligence cycles

        result = aegis.run_session(
            cycles=2,
            operator_enabled=True
        )

        assert result["status"] == "COMPLETED", result

        assert result["completed_cycles"] == 2

        print("Bounded autonomous session: PASSED")

        # TEST 10: Persistent activity

        restarted = AutonomyEngine()

        assert restarted.daily_cycle_count() == 3

        assert len(
            restarted.get_activity_history()
        ) > 0

        print("Persistent activity history: PASSED")

        # TEST 11: Persistent daily resource limit

        with patch(
            "core.autonomy.AUTONOMY_MAX_DAILY_CYCLES",
            3
        ):

            result = restarted.run_session(
                cycles=1,
                operator_enabled=True
            )

            assert result["status"] == "DAILY_LIMIT"

        print("Daily resource limits: PASSED")

        # TEST 12: Emergency shutdown

        aegis.emergency_shutdown()

        result = aegis.run_session(
            cycles=1,
            operator_enabled=True
        )

        assert result["status"] == "STOPPED"

        print("Emergency shutdown: PASSED")

        # TEST 13: Persistent shutdown

        restarted = AutonomyEngine()

        assert restarted.should_stop() is True

        print("Persistent shutdown: PASSED")

        # TEST 14: Authorized restart

        restarted.ethics.operator_resume()

        restarted = AutonomyEngine()

        assert restarted.should_stop() is False

        print("Authorized restart: PASSED")

        print(
            "\nALL AUTONOMOUS INTELLIGENCE TESTS PASSED"
        )
