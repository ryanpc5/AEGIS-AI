import hashlib
import json
import math
import os
import random
import time
import threading

from pathlib import Path

from config import DATA_DIR
from core.tokenizer import Tokenizer
from core.semantics import INTENTS
from core.ethics import EthicsEngine

EXAMPLES_FILE = DATA_DIR / "language_examples.json"
MODEL_FILE = DATA_DIR / "language_model.json"

INPUT_SIZE = 256
MAX_EXAMPLES = 2000
MAX_EPOCHS = 500
MAX_SECONDS = 120

LOCK = threading.RLock()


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


class LanguageClassifier:

    def __init__(self):

        self.tokenizer = Tokenizer()
        self.ethics = EthicsEngine()

        self.examples_file = Path(EXAMPLES_FILE)
        self.model_file = Path(MODEL_FILE)

    def features(self, text):

        tokens = self.tokenizer.tokenize(text)

        terms = tokens + [
            tokens[i] + "_" + tokens[i + 1]
            for i in range(len(tokens) - 1)
        ]

        indices = set()

        for term in terms:

            digest = hashlib.sha256(
                term.encode("utf-8")
            ).digest()

            index = int.from_bytes(
                digest[:4], "big"
            ) % INPUT_SIZE

            indices.add(index)

        return sorted(indices)

    def examples(self):

        return read_json(
            self.examples_file, []
        )

    def record_example(
        self,
        text,
        intent,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if intent not in INTENTS:
            return {"status": "INVALID_INTENT"}

        if (
            not isinstance(text, str)
            or not 1 <= len(text.strip()) <= 500
        ):
            return {"status": "INVALID_MESSAGE"}

        if self.ethics.detect_private_information(text):
            return {"status": "PRIVATE_INFORMATION"}

        features = self.features(text)

        if not features:
            return {"status": "EMPTY_FEATURES"}

        with LOCK:

            examples = self.examples()

            if len(examples) >= MAX_EXAMPLES:
                return {"status": "EXAMPLE_LIMIT"}

            if any(
                item["features"] == features
                for item in examples
            ):
                return {"status": "DUPLICATE"}

            examples.append({
                "features": features,
                "intent": intent
            })

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            write_json(
                self.examples_file,
                examples
            )

            return {
                "status": "RECORDED",
                "total_examples": len(examples)
            }

    def readiness(self):

        examples = self.examples()

        counts = {
            intent: 0
            for intent in INTENTS
        }

        for item in examples:
            counts[item["intent"]] += 1

        eligible = [
            intent
            for intent, count in counts.items()
            if count >= 5
        ]

        return {
            "total_examples": len(examples),
            "examples_by_intent": counts,
            "eligible_intents": eligible,
            "minimum_examples": 30,
            "ready": (
                len(examples) >= 30
                and len(eligible) >= 3
                and all(
                    count == 0 or count >= 5
                    for count in counts.values()
                )
            )
        }

    def probabilities(
        self, features, weights, biases
    ):

        scores = [
            bias + sum(
                row[index]
                for index in features
            )
            for row, bias in zip(
                weights, biases
            )
        ]

        maximum = max(scores)

        values = [
            math.exp(score - maximum)
            for score in scores
        ]

        total = sum(values)

        return [
            value / total
            for value in values
        ]

    def evaluate(
        self, dataset, weights, biases
    ):

        correct = 0
        loss = 0.0

        for item in dataset:

            probabilities = self.probabilities(
                item["features"],
                weights,
                biases
            )

            target = INTENTS.index(
                item["intent"]
            )

            predicted = max(
                range(len(INTENTS)),
                key=lambda i: probabilities[i]
            )

            correct += int(predicted == target)

            loss -= math.log(
                max(
                    probabilities[target],
                    1e-12
                )
            )

        return {
            "samples": len(dataset),
            "accuracy": correct / len(dataset),
            "loss": loss / len(dataset)
        }

    def train(
        self,
        epochs=100,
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

            if not self.readiness()["ready"]:

                return {
                    "status": "INSUFFICIENT_EXAMPLES",
                    "readiness": self.readiness()
                }

            rng = random.Random(42)

            training = []
            validation = []

            examples = self.examples()

            for intent in INTENTS:

                group = [
                    item
                    for item in examples
                    if item["intent"] == intent
                ]

                if not group:
                    continue

                rng.shuffle(group)

                count = max(
                    1,
                    round(len(group) * 0.25)
                )

                validation.extend(group[:count])
                training.extend(group[count:])

            weights = [
                [0.0] * INPUT_SIZE
                for _ in INTENTS
            ]

            biases = [0.0] * len(INTENTS)

            initial = self.evaluate(
                validation,
                weights,
                biases
            )

            rate = 0.05

            deadline = (
                time.monotonic() + MAX_SECONDS
            )

            for epoch in range(epochs):

                if self.ethics.is_shutdown():
                    return {"status": "STOPPED"}

                if time.monotonic() >= deadline:
                    return {"status": "TIME_LIMIT"}

                rng.shuffle(training)

                for index, item in enumerate(training):

                    if index % 32 == 0:

                        if self.ethics.is_shutdown():
                            return {"status": "STOPPED"}

                        if time.monotonic() >= deadline:
                            return {"status": "TIME_LIMIT"}

                    features = item["features"]

                    target = INTENTS.index(
                        item["intent"]
                    )

                    probabilities = self.probabilities(
                        features,
                        weights,
                        biases
                    )

                    for label in range(len(INTENTS)):

                        error = (
                            probabilities[label]
                            - int(label == target)
                        )

                        biases[label] -= rate * error

                        for feature in features:

                            weights[label][feature] -= (
                                rate * error
                            )

            final = self.evaluate(
                validation,
                weights,
                biases
            )

            report = {
                "status": "COMPLETED",
                "epochs": epochs,
                "initial_validation": initial,
                "final_validation": final,
                "training_samples": len(training),
                "validation_samples": len(validation),
                "parameters": (
                    INPUT_SIZE + 1
                ) * len(INTENTS),
                "experimental_only": True
            }

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            write_json(
                self.model_file,
                {
                    "format_version": 1,
                    "input_size": INPUT_SIZE,
                    "intents": list(INTENTS),
                    "weights": weights,
                    "biases": biases,
                    "report": report
                }
            )

            return report

    def predict(self, text):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if self.ethics.detect_private_information(text):
            return {"status": "PRIVATE_INFORMATION"}

        model = read_json(
            self.model_file, None
        )

        if model is None:
            return {"status": "UNTRAINED"}

        if (
            model["format_version"] != 1
            or model["input_size"] != INPUT_SIZE
            or model["intents"] != list(INTENTS)
        ):
            return {"status": "INVALID_MODEL"}

        weights = model["weights"]
        biases = model["biases"]

        if (
            len(weights) != len(INTENTS)
            or len(biases) != len(INTENTS)
            or any(
                len(row) != INPUT_SIZE
                for row in weights
            )
        ):
            return {"status": "INVALID_MODEL"}

        if not all(
            math.isfinite(value)
            for row in weights
            for value in row
        ) or not all(
            math.isfinite(value)
            for value in biases
        ):
            return {"status": "INVALID_MODEL"}

        features = self.features(text)

        if not features:
            return {"status": "EMPTY_FEATURES"}

        probabilities = self.probabilities(
            features,
            weights,
            biases
        )

        ranked = sorted(
            zip(INTENTS, probabilities),
            key=lambda item: item[1],
            reverse=True
        )

        return {
            "status": "PREDICTED",
            "intent": ranked[0][0],
            "score": ranked[0][1],
            "predictions": [
                {
                    "intent": intent,
                    "score": score
                }
                for intent, score in ranked
            ],
            "experimental_only": True,
            "controls_actions": False
        }
