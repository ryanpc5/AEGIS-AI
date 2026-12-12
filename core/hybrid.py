import json
import math
import os
import random
import time
import threading

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from config import DATA_DIR, RESEARCH_TOPICS
from core.neural import NeuralNetwork
from core.ethics import EthicsEngine
from core.hybrid_features import HybridFeatures


MODEL_FILE = DATA_DIR / "hybrid_model.json"
EXAMPLES_FILE = DATA_DIR / "hybrid_examples.json"
HISTORY_FILE = DATA_DIR / "hybrid_history.json"

ARCHITECTURE = (8, 16, 8, 1)

MAX_EXAMPLES = 2000
MAX_EPOCHS = 2000
MAX_TRAINING_SECONDS = 120

LOCK = threading.RLock()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default):
    path = Path(path)

    if not path.exists():
        return default

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def write_json(path, data):
    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            data,
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    os.replace(temporary, path)


class HybridIntelligence:

    def __init__(self):
        self.ethics = EthicsEngine()
        self.extractor = HybridFeatures()

        self.model_file = Path(MODEL_FILE)
        self.examples_file = Path(EXAMPLES_FILE)
        self.history_file = Path(HISTORY_FILE)

        self.network = self.load_network()

    def load_network(self):

        if self.model_file.exists():

            network = NeuralNetwork.load(
                self.model_file
            )

            if network.architecture != list(
                ARCHITECTURE
            ):
                raise ValueError(
                    "Invalid hybrid architecture"
                )

            return network

        return NeuralNetwork(
            architecture=ARCHITECTURE,
            learning_rate=0.15,
            seed=42
        )

    def examples(self):
        return read_json(
            self.examples_file,
            []
        )

    def history(self):
        return read_json(
            self.history_file,
            []
        )

    def record_feedback(
        self,
        topic,
        useful,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        if type(useful) is not bool:
            raise ValueError(
                "Feedback must be true or false"
            )

        with LOCK:

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            extracted = self.extractor.extract(
                topic
            )

            examples = self.examples()

            if len(examples) >= MAX_EXAMPLES:
                return {
                    "status": "EXAMPLE_LIMIT"
                }

            vector = extracted["vector"]

            for item in examples:
                if (
                    item["topic"] == topic
                    and item["vector"] == vector
                ):
                    return {
                        "status": "DUPLICATE",
                        "message":
                            "This feature snapshot "
                            "has already been reviewed."
                    }

            example = {
                "id": str(uuid4()),
                "timestamp": timestamp(),
                "topic": topic,
                "vector": vector,
                "target": int(useful),
                "source": "operator_review"
            }

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            write_json(
                self.examples_file,
                examples + [example]
            )

            return {
                "status": "RECORDED",
                "example": example,
                "total_examples": len(examples) + 1
            }

    def training_readiness(self):

        examples = self.examples()

        positive = sum(
            item["target"] == 1
            for item in examples
        )

        negative = sum(
            item["target"] == 0
            for item in examples
        )

        topics = len({
            item["topic"]
            for item in examples
        })

        return {
            "total_examples": len(examples),
            "positive_examples": positive,
            "negative_examples": negative,
            "distinct_topics": topics,
            "minimum_examples": 20,
            "ready": (
                len(examples) >= 20
                and positive >= 5
                and negative >= 5
                and topics >= 4
            )
        }

    def recommend(self, topic):

        with LOCK:

            permission = self.ethics.authorize(
                "analyze_knowledge",
                {"topic": topic}
            )

            if not permission["allowed"]:
                return permission

            extracted = self.extractor.extract(
                topic
            )

            symbolic = extracted[
                "symbolic_priority"
            ]

            neural = None
            neural_weight = 0.0

            if self.model_file.exists():

                self.network = self.load_network()

                neural = self.network.predict(
                    extracted["vector"]
                )

                history = self.history()

                if history:

                    evaluation = history[-1]

                    if evaluation.get(
                        "advisory_eligible"
                    ) is True:
                        neural_weight = 0.20

            combined = symbolic

            if neural_weight > 0:
                combined = (
                    symbolic * (1 - neural_weight)
                    + neural * 100 * neural_weight
                )

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            return {
                "status": "ANALYZED",
                "topic": topic,
                "symbolic_priority": symbolic,
                "neural_score": neural,
                "neural_weight": neural_weight,
                "hybrid_priority": round(
                    combined, 2
                ),
                "features": extracted["features"],
                "observations": extracted[
                    "observations"
                ],
                "human_review_required": True,
                "automatic_action": False,
                "limitations": [
                    "Neural score is not factual certainty.",
                    "Research recommendations are advisory.",
                    "Human approval remains necessary."
                ]
            }

    def rank_topics(self):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        results = []

        for topic in RESEARCH_TOPICS:

            result = self.recommend(topic)

            if result.get("status") != "ANALYZED":
                return result

            results.append(result)

        results.sort(
            key=lambda item: item["hybrid_priority"],
            reverse=True
        )

        return {
            "status": "RANKED",
            "recommendations": results,
            "automatic_action": False
        }

    def split_examples(self, examples):

        rng = random.Random(42)

        groups = {0: [], 1: []}

        for item in examples:
            groups[item["target"]].append(item)

        training = []
        validation = []

        for label in (0, 1):

            group = groups[label].copy()
            rng.shuffle(group)

            count = max(
                1,
                round(len(group) * 0.25)
            )

            validation.extend(group[:count])
            training.extend(group[count:])

        def convert(items):
            return [
                (item["vector"], item["target"])
                for item in items
            ]

        return (
            convert(training),
            convert(validation)
        )

    def train(
        self,
        epochs=1000,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        if (
            type(epochs) is not int
            or not 1 <= epochs <= MAX_EPOCHS
        ):
            return {"status": "INVALID_LIMIT"}

        with LOCK:

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            readiness = self.training_readiness()

            if not readiness["ready"]:
                return {
                    "status": "INSUFFICIENT_EXAMPLES",
                    "readiness": readiness
                }

            training, validation = (
                self.split_examples(
                    self.examples()
                )
            )

            candidate = NeuralNetwork(
                architecture=ARCHITECTURE,
                learning_rate=0.15,
                seed=42
            )

            initial = candidate.evaluate(
                validation
            )

            rng = random.Random(42)

            deadline = (
                time.monotonic()
                + MAX_TRAINING_SECONDS
            )

            completed = 0

            for epoch in range(epochs):

                if (
                    self.ethics.is_shutdown()
                    or time.monotonic() >= deadline
                ):
                    break

                samples = training.copy()
                rng.shuffle(samples)

                interrupted = False

                for index, (inputs, target) in enumerate(
                    samples
                ):

                    if index % 32 == 0:

                        if (
                            self.ethics.is_shutdown()
                            or time.monotonic() >= deadline
                        ):
                            interrupted = True
                            break

                    candidate.train_sample(
                        inputs, target
                    )

                if interrupted:
                    break

                completed = epoch + 1

            if self.ethics.is_shutdown():
                return {
                    "status": "STOPPED",
                    "model_saved": False
                }

            if completed != epochs:
                return {
                    "status": "TIME_LIMIT",
                    "epochs_completed": completed,
                    "model_saved": False
                }

            final = candidate.evaluate(
                validation
            )

            training_metrics = candidate.evaluate(
                training
            )

            positives = sum(
                target for _, target in validation
            )

            majority_baseline = max(
                positives,
                len(validation) - positives
            ) / len(validation)

            eligible = (
                len(validation) >= 10
                and final["accuracy"] >= 0.75
                and final["accuracy"] > majority_baseline
                and final["loss"] < initial["loss"]
            )

            report = {
                "timestamp": timestamp(),
                "status": "COMPLETED",
                "epochs_completed": completed,
                "training_metrics": training_metrics,
                "initial_validation_metrics": initial,
                "validation_metrics": final,
                "majority_baseline": majority_baseline,
                "training_samples": len(training),
                "validation_samples": len(validation),
                "advisory_eligible": eligible,
                "model_saved": True,
                "external_ai_used": False
            }

            if self.ethics.is_shutdown():
                return {
                    "status": "STOPPED",
                    "model_saved": False
                }

            candidate.save(self.model_file)

            write_json(
                self.history_file,
                (self.history() + [report])[-1000:]
            )

            self.network = candidate

            return report

    def status(self):

        return {
            "system": "AEGIS AI",
            "module": "Hybrid intelligence",
            "architecture": list(ARCHITECTURE),
            "parameters": self.network.parameter_count(),
            "model_saved": self.model_file.exists(),
            "shutdown_active": self.ethics.is_shutdown(),
            "training_readiness":
                self.training_readiness(),
            "latest_training":
                self.history()[-1:],
            "external_ai_used": False,
            "automatic_action": False
        }
