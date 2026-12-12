import json
import time
import sqlite3
import threading

from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from uuid import uuid4

from config import (
    NAME,
    MISSION,
    DATA_DIR,
    RESEARCH_TOPICS,
    MISSION_WEIGHTS,
    AUTONOMY_MAX_CYCLES,
    AUTONOMY_MAX_DAILY_CYCLES,
    AUTONOMY_MAX_SESSION_SECONDS,
    AUTONOMY_CYCLE_INTERVAL,
    AUTONOMY_HISTORY_LIMIT
)

from core.memory import Memory
from core.learning import LearningEngine
from core.ethics import EthicsEngine
from core.research import ResearchEngine
from core.controller import AegisController


class AutonomyEngine:

    # MODULE 1: SYSTEM INITIALIZATION

    def __init__(self, database=None):

        self.memory = Memory()
        self.learning = LearningEngine()
        self.ethics = EthicsEngine()
        self.research = ResearchEngine()
        self.controller = AegisController()

        self.database = Path(
            database or DATA_DIR / "autonomy.db"
        )

        self.database.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.stop_event = threading.Event()

        self.session_lock = threading.Lock()

        self.initialize_database()

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    @contextmanager
    def connection(self):

        db = sqlite3.connect(
            self.database,
            timeout=10
        )

        db.row_factory = sqlite3.Row

        try:
            with db:
                yield db
        finally:
            db.close()

    # MODULE 2: PERSISTENT ACTIVITY HISTORY

    def initialize_database(self):

        with self.connection() as db:

            db.executescript("""
                CREATE TABLE IF NOT EXISTS activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event TEXT NOT NULL,
                    details TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS cycles (
                    id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    status TEXT NOT NULL
                );
            """)

    def record_activity(self, event, details):

        with self.connection() as db:

            db.execute(
                """
                INSERT INTO activity
                (timestamp, event, details)
                VALUES (?, ?, ?)
                """,
                (
                    self.timestamp(),
                    event,
                    json.dumps(details, sort_keys=True)
                )
            )

            db.execute(
                """
                DELETE FROM activity
                WHERE id NOT IN (
                    SELECT id FROM activity
                    ORDER BY id DESC
                    LIMIT ?
                )
                """,
                (AUTONOMY_HISTORY_LIMIT,)
            )

    def get_activity_history(self, limit=100):

        limit = max(1, min(1000, int(limit)))

        with self.connection() as db:

            rows = db.execute(
                """
                SELECT * FROM activity
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [
            {
                "id": row["id"],
                "timestamp": row["timestamp"],
                "event": row["event"],
                "details": json.loads(
                    row["details"]
                )
            }
            for row in rows
        ]

    # MODULE 3: OPERATING RESOURCE LIMITS

    def daily_cycle_count(self):

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        with self.connection() as db:

            row = db.execute(
                """
                SELECT COUNT(*) AS total
                FROM cycles
                WHERE substr(timestamp, 1, 10) = ?
                """,
                (today,)
            ).fetchone()

        return row["total"]

    def reserve_cycle(self, topic):

        today = datetime.now(
            timezone.utc
        ).date().isoformat()

        cycle_id = str(uuid4())

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            row = db.execute(
                """
                SELECT COUNT(*) AS total
                FROM cycles
                WHERE substr(timestamp, 1, 10) = ?
                """,
                (today,)
            ).fetchone()

            if (
                row["total"]
                >= AUTONOMY_MAX_DAILY_CYCLES
            ):
                return None

            db.execute(
                """
                INSERT INTO cycles
                VALUES (?, ?, ?, 'STARTED')
                """,
                (
                    cycle_id,
                    self.timestamp(),
                    topic
                )
            )

        return cycle_id

    def finish_cycle(self, cycle_id, status):

        with self.connection() as db:

            db.execute(
                """
                UPDATE cycles
                SET status = ?
                WHERE id = ?
                """,
                (status, cycle_id)
            )

    def completed_topic_cycles(self, topic):

        with self.connection() as db:

            row = db.execute(
                """
                SELECT COUNT(*) AS total
                FROM cycles
                WHERE topic = ?
                AND status = 'COMPLETED'
                """,
                (topic,)
            ).fetchone()

        return row["total"]

    # MODULE 4: MISSION-DRIVEN GOAL SELECTION

    def evaluate_objectives(self):

        priorities = {
            item["topic"]: item["priority"]
            for item in
            self.learning.prioritize_research()
        }

        objectives = []

        for topic in RESEARCH_TOPICS:

            mission_score = MISSION_WEIGHTS.get(
                topic, 50
            )

            learning_score = priorities.get(
                topic, 50
            )

            previous_cycles = (
                self.completed_topic_cycles(topic)
            )

            novelty = 100 / (
                1 + previous_cycles
            )

            priority = (
                0.40 * mission_score
                + 0.45 * learning_score
                + 0.15 * novelty
            )

            objectives.append({
                "topic": topic,
                "mission_importance":
                    mission_score,
                "learning_priority":
                    learning_score,
                "novelty": round(novelty, 2),
                "previous_cycles":
                    previous_cycles,
                "priority": round(priority, 2)
            })

        return sorted(
            objectives,
            key=lambda item: item["priority"],
            reverse=True
        )

    def select_objective(self):

        if self.should_stop():
            return None

        objectives = self.evaluate_objectives()

        if not objectives:
            return None

        objective = objectives[0]

        self.record_activity(
            "objective_selected",
            objective
        )

        return objective

    # MODULE 5: SHUTDOWN MONITORING

    def should_stop(self):

        return (
            self.stop_event.is_set()
            or self.ethics.is_shutdown()
        )

    def stop_session(self):

        self.stop_event.set()

        self.record_activity(
            "session_stop_requested",
            {}
        )

        return {"status": "STOP_REQUESTED"}

    def emergency_shutdown(self):

        result = self.ethics.emergency_shutdown()

        self.stop_event.set()

        self.record_activity(
            "emergency_shutdown",
            {}
        )

        return result

    # MODULE 6: RESEARCH PLANNING

    def create_research_plan(self, topic):

        if self.should_stop():
            return {"status": "STOPPED"}

        plan = self.research.plan_research(topic)

        if plan["status"] != "PLANNED":
            return plan

        urls = [
            url
            for url in plan["candidate_urls"]
            if self.ethics.validate_research_url(url)
        ][:3]

        result = {
            "status": "PROPOSED",
            "topic": topic,
            "candidate_urls": urls,
            "human_approval_required": True,
            "network_access_performed": False
        }

        self.record_activity(
            "research_plan_created",
            {
                "topic": topic,
                "candidate_count": len(urls)
            }
        )

        return result

    # MODULE 7: INDEPENDENT INTELLIGENCE CYCLE

    def _run_cycle(self, deadline):

        if (
            self.should_stop()
            or time.monotonic() >= deadline
        ):
            return {"status": "STOPPED"}

        objective = self.select_objective()

        if objective is None:
            return {"status": "NO_OBJECTIVE"}

        topic = objective["topic"]

        cycle_id = self.reserve_cycle(topic)

        if cycle_id is None:
            return {"status": "DAILY_LIMIT"}

        status = "FAILED"

        try:

            self.record_activity(
                "cycle_started",
                {
                    "cycle_id": cycle_id,
                    "topic": topic
                }
            )

            if self.should_stop():
                status = "STOPPED"
                return {"status": status}

            # Protected adaptive learning includes
            # the existing independent reasoning engine.

            if time.monotonic() >= deadline:
                status = "TIME_LIMIT"
                return {"status": status}

            learning_report = (
                self.controller.learn(topic)
            )

            if (
                learning_report.get("allowed") is False
                or learning_report.get("status")
                in {"STOPPED", "BLOCKED"}
            ):
                status = "STOPPED"
                return {"status": status}

            if (
                self.should_stop()
                or time.monotonic() >= deadline
            ):
                status = "STOPPED"
                return {"status": status}

            reasoning_report = learning_report[
                "reasoning"
            ]

            research_plan = (
                self.create_research_plan(topic)
            )

            if (
                self.should_stop()
                or time.monotonic() >= deadline
                or research_plan.get("status")
                != "PROPOSED"
            ):
                status = "STOPPED"
                return {"status": status}

            summary = {
                "status": "COMPLETED",
                "cycle_id": cycle_id,
                "timestamp": self.timestamp(),
                "objective": objective,
                "observations":
                    reasoning_report.get(
                        "observations", 0
                    ),
                "conclusions": len(
                    reasoning_report.get(
                        "conclusions", []
                    )
                ),
                "hypotheses": len(
                    reasoning_report.get(
                        "hypotheses", []
                    )
                ),
                "contradictions": len(
                    reasoning_report.get(
                        "contradictions", []
                    )
                ),
                "research_plan": research_plan,
                "performance":
                    self.learning.evaluate_performance()
            }

            self.record_activity(
                "cycle_completed",
                {
                    "cycle_id": cycle_id,
                    "topic": topic,
                    "conclusions":
                        summary["conclusions"],
                    "hypotheses":
                        summary["hypotheses"],
                    "contradictions":
                        summary["contradictions"]
                }
            )

            status = "COMPLETED"

            return summary

        except Exception as error:

            self.record_activity(
                "cycle_failed",
                {
                    "cycle_id": cycle_id,
                    "error_type":
                        type(error).__name__
                }
            )

            return {
                "status": "FAILED",
                "error_type":
                    type(error).__name__
            }

        finally:

            self.finish_cycle(
                cycle_id,
                status
            )

    # MODULE 8: BOUNDED AUTONOMOUS OPERATION

    def run_session(
        self,
        cycles=1,
        operator_enabled=False
    ):

        if operator_enabled is not True:

            return {
                "status": "DISABLED",
                "reason":
                    "Operator authorization required"
            }

        if (
            type(cycles) is not int
            or cycles < 1
            or cycles > AUTONOMY_MAX_CYCLES
        ):

            return {
                "status": "INVALID_LIMIT",
                "maximum": AUTONOMY_MAX_CYCLES
            }

        if not self.session_lock.acquire(
            blocking=False
        ):
            return {"status": "BUSY"}

        try:

            if self.should_stop():
                return {"status": "STOPPED"}

            started = time.monotonic()

            deadline = (
                started
                + AUTONOMY_MAX_SESSION_SECONDS
            )

            results = []

            self.record_activity(
                "session_started",
                {"requested_cycles": cycles}
            )

            status = "COMPLETED"

            for number in range(cycles):

                if self.should_stop():
                    status = "STOPPED"
                    break

                if time.monotonic() >= deadline:
                    status = "TIME_LIMIT"
                    break

                result = self._run_cycle(
                    deadline
                )

                results.append(result)

                if result["status"] != "COMPLETED":
                    status = result["status"]
                    break

                if number + 1 < cycles:

                    wait_until = min(
                        deadline,
                        time.monotonic()
                        + AUTONOMY_CYCLE_INTERVAL
                    )

                    while (
                        time.monotonic()
                        < wait_until
                    ):

                        if self.should_stop():
                            break

                        self.stop_event.wait(0.25)

            if self.should_stop():
                status = "STOPPED"

            self.record_activity(
                "session_finished",
                {
                    "status": status,
                    "completed_cycles": sum(
                        item["status"] == "COMPLETED"
                        for item in results
                    )
                }
            )

            return {
                "system": NAME,
                "status": status,
                "mission": MISSION,
                "requested_cycles": cycles,
                "completed_cycles": sum(
                    item["status"] == "COMPLETED"
                    for item in results
                ),
                "elapsed_seconds": round(
                    time.monotonic() - started,
                    2
                ),
                "results": results,
                "automatic_network_access": False
            }

        finally:

            self.session_lock.release()

    # MODULE 9: HUMAN APPROVAL CHECKPOINT

    def request_research_approval(
        self, topic, url
    ):

        if self.should_stop():
            return {"status": "STOPPED"}

        if topic not in RESEARCH_TOPICS:
            return {"status": "BLOCKED"}

        return self.research.request_research(url)

    # Only an existing, valid human approval
    # can authorize this retrieval.

    def execute_approved_research(
        self, topic, url, approval_id
    ):

        if self.should_stop():
            return {"status": "STOPPED"}

        if topic not in RESEARCH_TOPICS:
            return {"status": "BLOCKED"}

        result = self.research.research(
            topic,
            url,
            approval_id
        )

        self.record_activity(
            "approved_research_result",
            {
                "topic": topic,
                "status": result["status"],
                "observations_found":
                    result.get(
                        "observations_found", 0
                    )
            }
        )

        return result

    # MODULE 10: SYSTEM STATUS

    def system_status(self):

        return {
            "system": NAME,
            "module": "Autonomous Intelligence",
            "mission": MISSION,
            "shutdown_active":
                self.ethics.is_shutdown(),
            "session_stop_requested":
                self.stop_event.is_set(),
            "stored_observations":
                self.memory.count(),
            "daily_cycles":
                self.daily_cycle_count(),
            "daily_cycle_limit":
                AUTONOMY_MAX_DAILY_CYCLES,
            "session_cycle_limit":
                AUTONOMY_MAX_CYCLES,
            "session_time_limit_seconds":
                AUTONOMY_MAX_SESSION_SECONDS,
            "objectives":
                self.evaluate_objectives(),
            "performance":
                self.learning.evaluate_performance(),
            "recent_activity":
                self.get_activity_history(10),
            "external_actions_require_approval":
                True
        }
