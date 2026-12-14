from core.pipeline_integrity import PipelineIntegrity
import time

from core.ethics import EthicsEngine
from core.knowledge_retrieval import KnowledgeRetrieval
from core.evidence_classifier import EvidenceClassifier
from core.evidence_evaluator import EvidenceEvaluator
from core.answer_constructor import AnswerConstructor
from core.answer_validator import AnswerValidator


class EvidenceIntelligence:

    VERSION = "1.0.0"

    PIPELINE = (
        "knowledge_retrieval",
        "evidence_classification",
        "evidence_evaluation",
        "answer_construction",
        "answer_validation"
    )

    def __init__(self, ethics=None):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.retrieval = KnowledgeRetrieval(
            ethics=self.ethics
        )

        self.classifier = EvidenceClassifier(
            ethics=self.ethics
        )

        self.evaluator = EvidenceEvaluator(
            ethics=self.ethics
        )

        self.constructor = AnswerConstructor(
            ethics=self.ethics
        )

        self.validator = AnswerValidator(
            ethics=self.ethics
        )

    def status(self):

        return {
            "system": "AEGIS AI",
            "module": "Unified Evidence Intelligence",
            "version": self.VERSION,
            "pipeline": list(self.PIPELINE),
            "module_count": len(self.PIPELINE),
            "shutdown_active": self.ethics.is_shutdown(),
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def failure(self, status, stages, started):

        return {
            "system": "AEGIS AI",
            "module": "Unified Evidence Intelligence",
            "version": self.VERSION,
            "status": status,
            "pipeline": stages,
            "response_release_allowed": False,
            "scientific_answer_available": False,
            "answer": (
                "The evidence intelligence pipeline "
                "could not safely complete this request."
            ),
            "claims": [],
            "references": [],
            "independently_verified": False,
            "processing_time_ms": round(
                (time.perf_counter() - started) * 1000,
                3
            ),
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def answer(self, question):

        started = time.perf_counter()
        stages = []

        if self.ethics.is_shutdown():
            return self.failure(
                "STOPPED", stages, started
            )

        if not isinstance(question, str):
            return self.failure(
                "INVALID_QUERY", stages, started
            )

        if not 1 <= len(question.strip()) <= 500:
            return self.failure(
                "INVALID_QUERY", stages, started
            )

        if self.ethics.detect_private_information(
            question
        ):
            return self.failure(
                "PRIVATE_INFORMATION", stages, started
            )

        authorization = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "unified_evidence_intelligence"}
        )

        if not authorization.get("allowed"):
            return self.failure(
                "BLOCKED", stages, started
            )

        def run_stage(name, operation, expected):

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            stage_start = time.perf_counter()

            try:

                result = operation()

                if not isinstance(result, dict):
                    result = {
                        "status": "INVALID_STAGE_RESULT"
                    }

            except Exception:

                result = {
                    "status": "STAGE_ERROR"
                }

            if self.ethics.is_shutdown():
                result = {"status": "STOPPED"}

            status = result.get(
                "status", "INVALID_STAGE_RESULT"
            )

            stages.append({
                "stage": name,
                "status": status,
                "completed": status == expected,
                "processing_time_ms": round(
                    (
                        time.perf_counter()
                        - stage_start
                    ) * 1000,
                    3
                )
            })

            return result

        # Stage 1: Knowledge retrieval.

        retrieved = run_stage(
            "knowledge_retrieval",
            lambda: self.retrieval.retrieve(question),
            "RETRIEVED"
        )

        if retrieved.get("status") != "RETRIEVED":
            return self.failure(
                retrieved.get("status"),
                stages,
                started
            )

        # Stage 2: Evidence classification.

        classified = run_stage(
            "evidence_classification",
            lambda: self.classifier.classify(
                question, retrieved
            ),
            "CLASSIFIED"
        )

        if classified.get("status") != "CLASSIFIED":
            return self.failure(
                classified.get("status"),
                stages,
                started
            )

        # Stage 3: Evidence evaluation.

        evaluated = run_stage(
            "evidence_evaluation",
            lambda: self.evaluator.evaluate(
                classified
            ),
            "EVALUATED"
        )

        if evaluated.get("status") != "EVALUATED":
            return self.failure(
                evaluated.get("status"),
                stages,
                started
            )

        # Stage 4: Scientific answer construction.

        constructed = run_stage(
            "answer_construction",
            lambda: self.constructor.construct(
                evaluated
            ),
            "CONSTRUCTED"
        )

        if constructed.get("status") != "CONSTRUCTED":
            return self.failure(
                constructed.get("status"),
                stages,
                started
            )

        # Stage 5: Answer validation.

        validated = run_stage(
            "answer_validation",
            lambda: self.validator.validate(
                constructed, evaluated
            ),
            "VALIDATED"
        )

        if validated.get("status") != "VALIDATED":
            return self.failure(
                validated.get("status"),
                stages,
                started
            )

        if (
            validated.get("validation_passed") is not True
            or validated.get(
                "response_release_allowed"
            ) is not True
        ):

            return self.failure(
                "VALIDATION_FAILED",
                stages,
                started
            )

        if self.ethics.is_shutdown():
            return self.failure(
                "STOPPED", stages, started
            )

        result = {
            "system": "AEGIS AI",
            "module": "Unified Evidence Intelligence",
            "version": self.VERSION,
            "status": "COMPLETED",
            "question": question,
            "answer": validated["answer"],
            "pipeline": stages,
            "stages_completed": sum(
                stage["completed"]
                for stage in stages
            ),
            "pipeline_complete": True,
            "readiness": evaluated["readiness"],
            "uncertainty": constructed["uncertainty"],
            "scientific_answer_available": validated[
                "scientific_answer_available"
            ],
            "response_release_allowed": True,
            "claims": validated["claims"],
            "references": validated["references"],
            "claim_count": len(validated["claims"]),
            "reference_count": len(
                validated["references"]
            ),
            "evidence_counts": classified["counts"],
            "validation_passed": True,
            "validation_checks": validated["checks"],
            "validation_checks_total": validated[
                "checks_total"
            ],
            "validation_checks_passed": validated[
                "checks_passed"
            ],
            "validation_checks_failed": validated[
                "checks_failed"
            ],
            "processing_time_ms": round(
                (time.perf_counter() - started) * 1000,
                3
            ),
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True,
            "limitations": [
                "Scientific truth is not independently verified.",
                "References have not been verified online.",
                "Operator review is not proof of accuracy.",
                "Semantic contradictions may remain undetected.",
                "The engine depends on available reviewed knowledge."
            ]
        }

        integrity = PipelineIntegrity().validate(
            result
        )

        if integrity.get("allowed") is not True:
            return self.failure(
                "PIPELINE_INTEGRITY_FAILED",
                [],
                started
            )

        if self.ethics.detect_private_information(
            str(result)
        ):
            return self.failure(
                "PRIVATE_INFORMATION",
                stages,
                started
            )

        if self.ethics.is_shutdown():
            return self.failure(
                "STOPPED", stages, started
            )

        return result
