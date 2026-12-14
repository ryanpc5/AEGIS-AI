from config import DATA_DIR, RESEARCH_TOPICS
from core.ethics import EthicsEngine
from core.generative import Engine
from core.memory_language import MemoryLanguage
from core.knowledge_graph import KnowledgeGraph
from core.reasoning import ReasoningEngine
from core.problem_solver import ProblemSolver
from core.unified_evidence import UnifiedEvidence


class IntelligenceIntegration:

    def __init__(self):
        self.ethics = EthicsEngine()

        self.neural = Engine(
            DATA_DIR / "generative",
            self.ethics.is_shutdown,
            self.ethics.detect_private_information
        )

        self.language = MemoryLanguage()
        self.graph = KnowledgeGraph()
        self.reasoning = ReasoningEngine()
        self.problem_solver = ProblemSolver()

        self.unified_evidence = UnifiedEvidence(
            ethics=self.ethics
        )

    def stopped(self):
        return self.ethics.is_shutdown()

    def respond(
        self,
        prompt,
        count=40,
        temperature=0.5,
        include_problem_solving=False
    ):
        if self.stopped():
            return {"status": "STOPPED"}

        if (
            not isinstance(prompt, str)
            or not 1 <= len(prompt.strip()) <= 500
        ):
            raise ValueError("Invalid prompt")

        if type(include_problem_solving) is not bool:
            raise ValueError("Invalid problem-solving setting")

        prompt = prompt.strip()

        if self.ethics.detect_private_information(prompt):
            return {"status": "PRIVATE_INFORMATION"}

        permission = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "integrated_intelligence"}
        )

        if not permission["allowed"]:
            return permission

        neural = self.neural.generate(
            prompt, count, temperature
        )

        if self.stopped():
            return {"status": "STOPPED"}

        if neural.get("status") != "GENERATED":
            return {
                "status": neural.get("status", "ERROR"),
                "message": "Neural generation unavailable."
            }

        language = self.language.respond(prompt)

        if self.stopped():
            return {"status": "STOPPED"}

        if language.get("status") != "RESPONDED":
            return {
                "status": language.get("status", "ERROR")
            }

        evidence = self.unified_evidence.integrate(
            prompt,
            language
        )

        if self.stopped():
            return {"status": "STOPPED"}

        if (
            not isinstance(evidence, dict)
            or evidence.get("status") != "COORDINATED"
            or evidence.get("response_release_allowed")
                is not True
        ):
            return {
                "status": "EVIDENCE_WITHHELD",
                "message": (
                    "The unified response could not "
                    "safely complete evidence processing."
                )
            }

        topic = language.get("topic")

        if topic not in RESEARCH_TOPICS:
            topic = "General"

        symbolic = self.reasoning.think(topic)

        if self.stopped():
            return {"status": "STOPPED"}

        disputed = {
            (
                item["subject"],
                item["relation"],
                item["object"]
            )
            for item in self.graph.contradictions()
        }

        relationships = [
            edge
            for edge in self.graph.search(
                prompt[:100], limit=20
            )
            if not edge["negative"]
            and self.graph.claim_key(edge) not in disputed
        ][:10]

        if self.stopped():
            return {"status": "STOPPED"}

        problem = None

        if include_problem_solving:
            problem = self.problem_solver.solve(prompt)

        if self.stopped():
            return {"status": "STOPPED"}

        report = {
            "system": "AEGIS AI",
            "module": "Intelligence Integration",
            "status": "INTEGRATED",
            "prompt": prompt,
            "topic": topic,
            "neural_generation": neural,
            "language_response": evidence["answer"],
            "final_response": evidence["answer"],
            "unified_evidence": evidence,
            "scientific_answer_available": evidence.get(
                "scientific_answer_available", False
            ),
            "evidence_pipeline_used": evidence.get(
                "evidence_pipeline_used", False
            ),
            "experimental_neural_output": True,
            "conversational_memories": language.get(
                "recalled_memories", []
            ),
            "symbolic_reasoning": {
                "observations": symbolic.get(
                    "observations", 0
                ),
                "conclusions": symbolic.get(
                    "conclusions", []
                )[:10],
                "contradictions": symbolic.get(
                    "contradictions", []
                )[:10],
                "hypotheses": symbolic.get(
                    "hypotheses", []
                )[:10]
            },
            "knowledge_graph": relationships,
            "problem_solving": problem,
            "integration": {
                "neural_generation_used": True,
                "language_intelligence_used": True,
                "unified_evidence_used": True,
                "scientific_output_separated": True,
                "automatic_storage": False,
                "symbolic_reasoning_used": True,
                "memory_retrieval_attempted": True,
                "knowledge_graph_searched": True,
                "problem_solving_requested":
                    include_problem_solving,
                "external_ai_used": False,
                "network_access_performed": False,
                "automatic_training": False,
                "automatic_execution": False,
                "independently_verified": False,
                "human_review_required": True
            },
            "limitations": [
                "Neural text may be inaccurate or repetitive.",
                "Neural output is not scientific evidence.",
                "Evidence validation checks consistency, not truth.",
                "Stored claims are not automatically verified.",
                "Retrieved knowledge does not condition "
                "the transformer in this version.",
                "Problem-solving strategies require human review."
            ]
        }

        if self.ethics.detect_private_information(
            str(report)
        ):
            return {
                "status": "WITHHELD",
                "message": "Potential private information."
            }

        if self.stopped():
            return {"status": "STOPPED"}

        return report
