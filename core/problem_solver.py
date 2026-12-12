import json
import math
import sqlite3
import uuid

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

from config import DATA_DIR, RESEARCH_TOPICS

from core.ethics import EthicsEngine
from core.reasoning import ReasoningEngine
from core.learning import LearningEngine
from core.knowledge_graph import KnowledgeGraph
from core.conversation_memory import ConversationMemory
from core.language import LanguageIntelligence

DATABASE = DATA_DIR / "problem_solver.db"

WEIGHTS = {
    "effectiveness": 0.30,
    "feasibility": 0.20,
    "evidence": 0.20,
    "efficiency": 0.10,
    "safety": 0.20
}

STRATEGIES = (
    {
        "id": "research",
        "name": "Evidence-first investigation",
        "description": (
            "Investigate the problem and compare "
            "available evidence before acting."
        ),
        "steps": [
            "Define the problem and measurable objective",
            "Identify missing information",
            "Review relevant reliable sources",
            "Compare possible interventions",
            "Submit findings for human review"
        ],
        "ratings": [65, 85, 0, 80, 90]
    },
    {
        "id": "pilot",
        "name": "Small-scale pilot",
        "description": (
            "Evaluate a limited, reversible pilot "
            "before considering wider implementation."
        ),
        "steps": [
            "Define a measurable success criterion",
            "Identify a low-risk test",
            "Estimate required resources",
            "Obtain appropriate approval",
            "Evaluate results before expansion"
        ],
        "ratings": [75, 65, 0, 65, 70]
    },
    {
        "id": "optimization",
        "name": "Optimize existing resources",
        "description": (
            "Identify improvements using available "
            "resources and established approaches."
        ),
        "steps": [
            "Inventory available resources",
            "Identify current inefficiencies",
            "Compare improvement opportunities",
            "Estimate costs and limitations",
            "Review a prioritized improvement plan"
        ],
        "ratings": [70, 75, 0, 85, 75]
    },
    {
        "id": "collaboration",
        "name": "Expert collaboration",
        "description": (
            "Seek qualified expertise and independent "
            "review of the proposed solution."
        ),
        "steps": [
            "Identify relevant expertise",
            "Prepare a clear problem statement",
            "Develop questions for expert review",
            "Compare independent recommendations",
            "Document unresolved disagreements"
        ],
        "ratings": [80, 60, 0, 55, 85]
    }
)


class ProblemSolver:

    def __init__(self, database=None):

        self.database = Path(database or DATABASE)

        self.database.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.ethics = EthicsEngine()
        self.reasoning = ReasoningEngine()
        self.learning = LearningEngine()
        self.graph = KnowledgeGraph()
        self.memory = ConversationMemory()
        self.language = LanguageIntelligence()

        self.initialize()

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

    @staticmethod
    def timestamp():

        return datetime.now(
            timezone.utc
        ).isoformat()

    def initialize(self):

        with self.connection() as db:

            db.execute("""
                CREATE TABLE IF NOT EXISTS solutions (
                    id TEXT PRIMARY KEY,
                    problem TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    report TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id TEXT PRIMARY KEY,
                    solution_id TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    successful INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS
                one_review_per_solution
                ON feedback(solution_id)
            """)

    @staticmethod
    def validate_number(value, name):

        if type(value) not in (int, float):
            raise ValueError(name + " must be numeric")

        if not math.isfinite(value) or value < 0:
            raise ValueError(name + " must be finite and nonnegative")

        return float(value)

    def validate_problem(self, problem):

        if not isinstance(problem, str):
            raise ValueError("Problem must be text")

        problem = problem.strip()

        if not 5 <= len(problem) <= 500:
            raise ValueError(
                "Problem must contain 5 to 500 characters"
            )

        if self.ethics.detect_private_information(problem):
            raise ValueError(
                "Possible private information detected"
            )

        return problem

    def validate_constraints(self, constraints=None):

        if constraints is None:
            constraints = {}

        if not isinstance(constraints, dict):
            raise ValueError("Invalid constraints")

        allowed = {"budget", "days"}

        if set(constraints) - allowed:
            raise ValueError("Unknown constraint")

        result = {}

        for key in allowed:

            value = constraints.get(key)

            result[key] = (
                None
                if value is None
                else self.validate_number(value, key)
            )

        return result

    def decompose(self, problem):

        problem = self.validate_problem(problem)

        return [
            {
                "stage": 1,
                "task": "Define the objective",
                "detail": problem
            },
            {
                "stage": 2,
                "task": "Identify constraints",
                "detail": (
                    "Determine budget, time, resources "
                    "and nonnegotiable requirements."
                )
            },
            {
                "stage": 3,
                "task": "Collect evidence",
                "detail": (
                    "Retrieve relevant knowledge and "
                    "identify missing information."
                )
            },
            {
                "stage": 4,
                "task": "Generate alternatives",
                "detail": (
                    "Compare research, pilot, optimization "
                    "and collaboration strategies."
                )
            },
            {
                "stage": 5,
                "task": "Evaluate alternatives",
                "detail": (
                    "Compare constraints, uncertainty "
                    "and potential consequences."
                )
            },
            {
                "stage": 6,
                "task": "Human review",
                "detail": (
                    "Validate assumptions before "
                    "authorizing any implementation."
                )
            }
        ]

    def identify_topic(self, problem):

        analysis = self.language.semantics.analyze(
            problem,
            None
        )

        topic = analysis.get("topic")

        if topic in RESEARCH_TOPICS:
            return topic

        return "General"

    def collect_evidence(self, problem, topic):

        if self.ethics.is_shutdown():
            return {}

        report = self.reasoning.think(topic)

        disputed = {
            self.graph.claim_key(item)
            for item in self.graph.contradictions()
        }

        graph_matches = self.graph.search(
            problem[:100],
            limit=20
        )

        graph_matches = [
            edge for edge in graph_matches
            if not edge["negative"]
            and self.graph.claim_key(edge)
            not in disputed
        ][:10]

        memories = self.memory.recall(
            problem,
            limit=5
        )

        return {
            "topic": topic,
            "observations": report.get(
                "observations", 0
            ),
            "symbolic_conclusions": report.get(
                "conclusions", []
            )[:10],
            "symbolic_contradictions": report.get(
                "contradictions", []
            )[:10],
            "graph_relationships": graph_matches,
            "graph_inferences": [
                item for item in self.graph.infer()
                if any(
                    item["subject"] == edge["subject"]
                    or item["object"] == edge["object"]
                    for edge in graph_matches
                )
            ][:10],
            "recalled_memories": memories,
            "independently_verified": False
        }

    def strategy_history(self):

        with self.connection() as db:

            rows = db.execute("""
                SELECT strategy,
                       COUNT(*) AS reviews,
                       SUM(successful) AS successes
                FROM feedback
                GROUP BY strategy
            """).fetchall()

        return {
            row["strategy"]: dict(row)
            for row in rows
        }

    def feedback_adjustment(self, strategy):

        record = self.strategy_history().get(
            strategy
        )

        if not record:
            return 0.0

        reviews = record["reviews"]
        successes = record["successes"]

        # Smoothed, bounded operator feedback.
        rate = (successes + 2) / (reviews + 4)

        return round((rate - 0.5) * 20, 2)

    def generate_candidates(self, evidence):

        candidates = []

        for strategy in STRATEGIES:

            ratings = dict(zip(
                WEIGHTS.keys(),
                strategy["ratings"]
            ))

            # No independently verified evidence is
            # established by retrieval alone.
            ratings["evidence"] = 0

            candidates.append({
                "id": strategy["id"],
                "name": strategy["name"],
                "description": strategy["description"],
                "steps": list(strategy["steps"]),
                "ratings": ratings,
                "estimated_cost": None,
                "estimated_days": None,
                "ratings_are_assumptions": True,
                "evidence_requires_review": True,
                "execution_authorized": False
            })

        return candidates

    def evaluate_candidate(
        self,
        candidate,
        constraints=None
    ):

        constraints = self.validate_constraints(
            constraints
        )

        ratings = candidate.get("ratings", {})

        if set(ratings) != set(WEIGHTS):
            raise ValueError("Missing decision ratings")

        score = 0.0

        for key, weight in WEIGHTS.items():

            value = self.validate_number(
                ratings[key],
                key
            )

            if value > 100:
                raise ValueError(
                    "Ratings must be between 0 and 100"
                )

            score += value * weight

        violations = []
        unknown = []

        for constraint, estimate_key in (
            ("budget", "estimated_cost"),
            ("days", "estimated_days")
        ):

            maximum = constraints[constraint]
            estimate = candidate.get(estimate_key)

            if estimate is not None:

                estimate = self.validate_number(
                    estimate,
                    estimate_key
                )

            if maximum is None:
                continue

            if estimate is None:

                unknown.append(constraint)

            elif estimate > maximum:

                violations.append(constraint)

        adjustment = self.feedback_adjustment(
            candidate["id"]
        )

        score = max(
            0,
            min(100, score + adjustment)
        )

        if violations:

            status = "EXCLUDED"

        elif unknown:

            status = "CONSTRAINTS_UNVERIFIED"

        else:

            status = "ELIGIBLE_FOR_REVIEW"

        return {
            **candidate,
            "score": round(score, 2),
            "feedback_adjustment": adjustment,
            "constraint_status": status,
            "violations": violations,
            "unknown_constraints": unknown,
            "human_review_required": True
        }

    def rank_candidates(
        self,
        candidates,
        constraints=None
    ):

        evaluated = [
            self.evaluate_candidate(
                candidate,
                constraints
            )
            for candidate in candidates
        ]

        order = {
            "ELIGIBLE_FOR_REVIEW": 0,
            "CONSTRAINTS_UNVERIFIED": 1,
            "EXCLUDED": 2
        }

        return sorted(
            evaluated,
            key=lambda item: (
                order[item["constraint_status"]],
                -item["score"]
            )
        )

    def solve(
        self,
        problem,
        constraints=None,
        estimates=None
    ):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        problem = self.validate_problem(problem)

        constraints = self.validate_constraints(
            constraints
        )

        permission = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "problem_solving"}
        )

        if not permission["allowed"]:
            return permission

        topic = self.identify_topic(problem)

        evidence = self.collect_evidence(
            problem,
            topic
        )

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        candidates = self.generate_candidates(
            evidence
        )

        if estimates is not None:

            if not isinstance(estimates, dict):
                raise ValueError("Invalid estimates")

            valid_ids = {
                item["id"] for item in candidates
            }

            if set(estimates) - valid_ids:
                raise ValueError("Unknown strategy")

            for candidate in candidates:

                supplied = estimates.get(
                    candidate["id"], {}
                )

                if not isinstance(supplied, dict):
                    raise ValueError("Invalid estimate")

                if set(supplied) - {
                    "estimated_cost",
                    "estimated_days"
                }:
                    raise ValueError("Unknown estimate")

                for key in (
                    "estimated_cost",
                    "estimated_days"
                ):

                    if key in supplied:

                        candidate[key] = (
                            self.validate_number(
                                supplied[key],
                                key
                            )
                        )

        ranked = self.rank_candidates(
            candidates,
            constraints
        )

        eligible = [
            item for item in ranked
            if item["constraint_status"]
            == "ELIGIBLE_FOR_REVIEW"
        ]

        recommended = (
            eligible[0] if eligible else None
        )

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return {
            "system": "AEGIS AI",
            "module": "Advanced problem solving",
            "status": "ANALYZED",
            "problem": problem,
            "topic": topic,
            "timestamp": self.timestamp(),
            "constraints": constraints,
            "decomposition": self.decompose(problem),
            "evidence": evidence,
            "candidates": ranked,
            "recommended": recommended,
            "research_questions": [
                "What evidence directly supports each approach?",
                "What resources are actually available?",
                "What costs and time requirements are realistic?",
                "What risks require qualified expert review?",
                "How will success be measured?"
            ],
            "learning_strategy":
                self.learning.adapt_strategy(),
            "uncertainty": "HIGH",
            "human_review_required": True,
            "automatic_execution": False,
            "external_ai_used": False,
            "limitations": [
                "Candidates are general planning templates.",
                "Scores use heuristic assumptions.",
                "Retrieved claims are not verified facts.",
                "Unknown costs and time are not treated as zero.",
                "Experimental neural models do not validate solutions."
            ]
        }

    def save_solution(
        self,
        problem,
        strategy,
        constraints=None,
        estimates=None,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {"status": "AUTHORIZATION_REQUIRED"}

        report = self.solve(
            problem,
            constraints,
            estimates
        )

        if report.get("status") != "ANALYZED":
            return report

        candidate = next(
            (
                item for item in report["candidates"]
                if item["id"] == strategy
            ),
            None
        )

        if candidate is None:
            raise ValueError("Unknown strategy")

        if candidate["constraint_status"] != (
            "ELIGIBLE_FOR_REVIEW"
        ):

            return {
                "status": "CONSTRAINTS_NOT_SATISFIED"
            }

        solution_id = str(uuid.uuid4())

        # Save only the selected plan, not recalled
        # personal memories or raw evidence records.
        saved_report = {
            "candidate": candidate,
            "constraints": report["constraints"],
            "uncertainty": report["uncertainty"],
            "execution_authorized": False
        }

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            count = db.execute("""
                SELECT COUNT(*) FROM solutions
            """).fetchone()[0]

            if count >= 10000:
                return {"status": "STORAGE_LIMIT"}

            db.execute("""
                INSERT INTO solutions
                VALUES (?, ?, ?, ?, ?)
            """, (
                solution_id,
                report["problem"],
                strategy,
                json.dumps(saved_report),
                self.timestamp()
            ))

        return {
            "status": "SAVED",
            "id": solution_id,
            "strategy": strategy
        }

    def record_feedback(
        self,
        solution_id,
        successful,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {"status": "AUTHORIZATION_REQUIRED"}

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if type(successful) is not bool:
            raise ValueError("Feedback must be boolean")

        if not isinstance(solution_id, str):
            raise ValueError("Invalid solution ID")

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            solution = db.execute("""
                SELECT strategy FROM solutions
                WHERE id = ?
            """, (solution_id,)).fetchone()

            if solution is None:
                return {"status": "NOT_FOUND"}

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            try:

                db.execute("""
                    INSERT INTO feedback
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    str(uuid.uuid4()),
                    solution_id,
                    solution["strategy"],
                    int(successful),
                    self.timestamp()
                ))

            except sqlite3.IntegrityError:

                return {"status": "ALREADY_REVIEWED"}

        return {"status": "FEEDBACK_RECORDED"}

    def history(self):

        with self.connection() as db:

            rows = db.execute("""
                SELECT * FROM solutions
                ORDER BY created_at DESC
                LIMIT 100
            """).fetchall()

        result = []

        for row in rows:

            item = dict(row)

            item["report"] = json.loads(
                item["report"]
            )

            result.append(item)

        return result

    def status(self):

        with self.connection() as db:

            solutions = db.execute("""
                SELECT COUNT(*) FROM solutions
            """).fetchone()[0]

            feedback = db.execute("""
                SELECT COUNT(*) FROM feedback
            """).fetchone()[0]

        return {
            "system": "AEGIS AI",
            "module": "Advanced problem solving",
            "saved_solutions": solutions,
            "reviewed_outcomes": feedback,
            "available_strategies": len(STRATEGIES),
            "strategy_history": self.strategy_history(),
            "shutdown_active": self.ethics.is_shutdown(),
            "automatic_execution": False,
            "external_ai_used": False
        }
