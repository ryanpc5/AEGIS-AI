import tempfile
import threading
import unittest

from pathlib import Path
from unittest.mock import patch, MagicMock
from functools import wraps

from flask import (
    Flask,
    jsonify,
    request,
    session
)

from core.problem_solver import ProblemSolver
from core.problem_web import register_problem_routes


class ProblemTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp.cleanup)

        root = Path(self.temp.name)

        targets = {
            "DATABASE": root / "problem.db",
            "ReasoningEngine": MagicMock(),
            "LearningEngine": MagicMock(),
            "KnowledgeGraph": MagicMock(),
            "ConversationMemory": MagicMock(),
            "LanguageIntelligence": MagicMock()
        }

        for name, replacement in targets.items():

            patcher = patch(
                "core.problem_solver." + name,
                replacement
            )

            patcher.start()

            self.addCleanup(patcher.stop)

        patcher = patch(
            "core.ethics.DATA_DIR",
            root
        )

        patcher.start()

        self.addCleanup(patcher.stop)

        self.solver = ProblemSolver()

        self.solver.language.semantics.analyze.return_value = {
            "topic": "Clean energy"
        }

        self.solver.reasoning.think.return_value = {
            "observations": 0,
            "conclusions": [],
            "contradictions": []
        }

        self.solver.graph.contradictions.return_value = []
        self.solver.graph.search.return_value = []
        self.solver.graph.infer.return_value = []
        self.solver.memory.recall.return_value = []

        self.solver.learning.adapt_strategy.return_value = {
            "mode": "Initial learning"
        }

        self.problem = (
            "Improve household energy efficiency"
        )

    def solve(self, constraints=None, estimates=None):

        return self.solver.solve(
            self.problem,
            constraints,
            estimates
        )

    def save(self):

        return self.solver.save_solution(
            self.problem,
            "research",
            operator_enabled=True
        )

    def test_01_initialization(self):

        self.assertEqual(
            self.solver.status()["saved_solutions"],
            0
        )

    def test_02_problem_validation(self):

        with self.assertRaises(ValueError):

            self.solver.solve("")

    def test_03_private_information(self):

        with self.assertRaises(ValueError):

            self.solver.solve(
                "Contact test@example.com"
            )

    def test_04_negative_budget(self):

        with self.assertRaises(ValueError):

            self.solve({"budget": -1})

    def test_05_nonfinite_budget(self):

        with self.assertRaises(ValueError):

            self.solve({"budget": float("inf")})

    def test_06_unknown_constraint(self):

        with self.assertRaises(ValueError):

            self.solve({"unknown": 1})

    def test_07_decomposition(self):

        self.assertEqual(
            len(self.solve()["decomposition"]),
            6
        )

    def test_08_candidate_generation(self):

        self.assertEqual(
            len(self.solve()["candidates"]),
            4
        )

    def test_09_topic_identification(self):

        self.assertEqual(
            self.solve()["topic"],
            "Clean energy"
        )

    def test_10_score_bounds(self):

        for item in self.solve()["candidates"]:

            self.assertGreaterEqual(
                item["score"], 0
            )

            self.assertLessEqual(
                item["score"], 100
            )

    def test_11_weighted_score(self):

        candidate = self.solver.generate_candidates(
            {}
        )[0]

        candidate["ratings"] = {
            key: 80
            for key in candidate["ratings"]
        }

        result = self.solver.evaluate_candidate(
            candidate
        )

        self.assertEqual(result["score"], 80)

    def test_12_budget_violation(self):

        result = self.solve(
            {"budget": 100},
            {
                "research": {
                    "estimated_cost": 200
                }
            }
        )

        item = next(
            item for item in result["candidates"]
            if item["id"] == "research"
        )

        self.assertEqual(
            item["constraint_status"],
            "EXCLUDED"
        )

    def test_13_time_violation(self):

        result = self.solve(
            {"days": 5},
            {
                "pilot": {
                    "estimated_days": 10
                }
            }
        )

        item = next(
            item for item in result["candidates"]
            if item["id"] == "pilot"
        )

        self.assertIn(
            "days", item["violations"]
        )

    def test_14_unknown_estimates(self):

        result = self.solve(
            {"budget": 100}
        )

        self.assertIsNone(
            result["recommended"]
        )

    def test_15_eligible_candidate(self):

        result = self.solve(
            {"budget": 100},
            {
                "research": {
                    "estimated_cost": 50
                }
            }
        )

        self.assertEqual(
            result["recommended"]["id"],
            "research"
        )

    def test_16_no_execution(self):

        self.assertFalse(
            self.solve()["automatic_execution"]
        )

    def test_17_no_external_ai(self):

        self.assertFalse(
            self.solve()["external_ai_used"]
        )

    def test_18_uncertainty(self):

        self.assertEqual(
            self.solve()["uncertainty"],
            "HIGH"
        )

    def test_19_save_authorization(self):

        result = self.solver.save_solution(
            self.problem,
            "research"
        )

        self.assertEqual(
            result["status"],
            "AUTHORIZATION_REQUIRED"
        )

    def test_20_save_solution(self):

        self.assertEqual(
            self.save()["status"],
            "SAVED"
        )

    def test_21_persistence(self):

        self.save()

        self.assertEqual(
            ProblemSolver().status()[
                "saved_solutions"
            ],
            1
        )

    def test_22_unverified_save_blocked(self):

        result = self.solver.save_solution(
            self.problem,
            "research",
            {"budget": 100},
            operator_enabled=True
        )

        self.assertEqual(
            result["status"],
            "CONSTRAINTS_NOT_SATISFIED"
        )

    def test_23_feedback_authorization(self):

        result = self.solver.record_feedback(
            self.save()["id"],
            True
        )

        self.assertEqual(
            result["status"],
            "AUTHORIZATION_REQUIRED"
        )

    def test_24_positive_feedback(self):

        result = self.solver.record_feedback(
            self.save()["id"],
            True,
            operator_enabled=True
        )

        self.assertEqual(
            result["status"],
            "FEEDBACK_RECORDED"
        )

        self.assertGreater(
            self.solver.feedback_adjustment(
                "research"
            ),
            0
        )

    def test_25_negative_feedback(self):

        self.solver.record_feedback(
            self.save()["id"],
            False,
            operator_enabled=True
        )

        self.assertLess(
            self.solver.feedback_adjustment(
                "research"
            ),
            0
        )

    def test_26_duplicate_feedback(self):

        solution_id = self.save()["id"]

        for _ in range(2):

            result = self.solver.record_feedback(
                solution_id,
                True,
                operator_enabled=True
            )

        self.assertEqual(
            result["status"],
            "ALREADY_REVIEWED"
        )

    def test_27_shutdown(self):

        self.solver.ethics.emergency_shutdown()

        self.assertEqual(
            self.solve()["status"],
            "STOPPED"
        )

    def test_28_resume(self):

        self.solver.ethics.emergency_shutdown()
        self.solver.ethics.operator_resume()

        self.assertEqual(
            self.solve()["status"],
            "ANALYZED"
        )

    def test_29_memory_not_saved(self):

        self.save()

        report = self.solver.history()[0]["report"]

        self.assertNotIn(
            "recalled_memories",
            report
        )

    def test_30_graph_integration(self):

        self.solve()

        self.solver.graph.search.assert_called()

        self.solver.graph.infer.assert_called()

    def test_31_reasoning_integration(self):

        self.solve()

        self.solver.reasoning.think.assert_called_with(
            "Clean energy"
        )

    def test_32_learning_integration(self):

        self.solve()

        self.solver.learning.adapt_strategy.assert_called()

    def make_client(self):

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

        register_problem_routes(
            app,
            authenticated,
            threading.Lock()
        )

        patcher = patch(
            "core.problem_web.ProblemSolver",
            return_value=self.solver
        )

        patcher.start()

        self.addCleanup(patcher.stop)

        return app.test_client()

    def login(self, client):

        with client.session_transaction() as s:

            s["authenticated"] = True
            s["csrf"] = "test-token"

    def test_33_authentication(self):

        client = self.make_client()

        self.assertEqual(
            client.get(
                "/api/problem/status"
            ).status_code,
            401
        )

    def test_34_dashboard(self):

        client = self.make_client()

        self.login(client)

        self.assertEqual(
            client.get("/problem").status_code,
            200
        )

    def test_35_csrf(self):

        client = self.make_client()

        self.login(client)

        self.assertEqual(
            client.post(
                "/api/problem/solve",
                json={"problem": self.problem}
            ).status_code,
            403
        )

    def test_36_website_solve(self):

        client = self.make_client()

        self.login(client)

        response = client.post(
            "/api/problem/solve",
            json={"problem": self.problem},
            headers={
                "X-CSRF-Token": "test-token"
            }
        )

        self.assertEqual(
            response.get_json()["status"],
            "ANALYZED"
        )

    def test_37_website_save_confirmation(self):

        client = self.make_client()

        self.login(client)

        response = client.post(
            "/api/problem/save",
            json={
                "problem": self.problem,
                "strategy": "research"
            },
            headers={
                "X-CSRF-Token": "test-token"
            }
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_38_website_shutdown(self):

        client = self.make_client()

        self.login(client)

        self.solver.ethics.emergency_shutdown()

        response = client.post(
            "/api/problem/solve",
            json={"problem": self.problem},
            headers={
                "X-CSRF-Token": "test-token"
            }
        )

        self.assertEqual(
            response.status_code,
            409
        )

    def test_39_invalid_estimate(self):

        with self.assertRaises(ValueError):

            self.solve(
                {"budget": 100},
                {
                    "research": {
                        "estimated_cost": -5
                    }
                }
            )

    def test_40_unknown_strategy(self):

        with self.assertRaises(ValueError):

            self.solve(
                estimates={
                    "invalid_strategy": {}
                }
            )


if __name__ == "__main__":

    unittest.main(verbosity=2)
