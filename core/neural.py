import math
import random
import json
import os

from pathlib import Path


class NeuralNetwork:

    def __init__(
        self,
        architecture=(8, 10, 6, 1),
        learning_rate=0.3,
        seed=42
    ):

        self.architecture = list(architecture)
        self.learning_rate = float(learning_rate)

        if (
            len(self.architecture) < 2
            or len(self.architecture) > 5
            or self.architecture[-1] != 1
            or any(
                type(n) is not int or not 1 <= n <= 64
                for n in self.architecture
            )
        ):
            raise ValueError("Invalid architecture")

        if not 0 < self.learning_rate <= 1:
            raise ValueError("Invalid learning rate")

        rng = random.Random(seed)

        self.weights = []
        self.biases = []

        for i in range(len(self.architecture) - 1):

            inputs = self.architecture[i]
            outputs = self.architecture[i + 1]

            limit = math.sqrt(6 / (inputs + outputs))

            layer = [
                [
                    rng.uniform(-limit, limit)
                    for _ in range(inputs)
                ]
                for _ in range(outputs)
            ]

            self.weights.append(layer)
            self.biases.append([0.0] * outputs)

    @staticmethod
    def sigmoid(value):

        if value >= 0:
            return 1 / (1 + math.exp(-value))

        exponential = math.exp(value)

        return exponential / (1 + exponential)

    def forward(self, inputs):

        if len(inputs) != self.architecture[0]:
            raise ValueError("Incorrect input count")

        values = [float(x) for x in inputs]

        if any(
            not math.isfinite(x) or not 0 <= x <= 1
            for x in values
        ):
            raise ValueError("Inputs must be between 0 and 1")

        activations = [values]

        for weights, biases in zip(
            self.weights,
            self.biases
        ):

            previous = activations[-1]

            current = []

            for row, bias in zip(weights, biases):

                weighted_sum = sum(
                    weight * value
                    for weight, value in zip(row, previous)
                ) + bias

                current.append(
                    self.sigmoid(weighted_sum)
                )

            activations.append(current)

        return activations

    def predict(self, inputs):

        return self.forward(inputs)[-1][0]

    @staticmethod
    def loss(prediction, target):

        prediction = max(
            1e-12,
            min(1 - 1e-12, prediction)
        )

        return -(
            target * math.log(prediction)
            + (1 - target) * math.log(1 - prediction)
        )

    def train_sample(self, inputs, target):

        target = float(target)

        if target not in (0.0, 1.0):
            raise ValueError("Target must be zero or one")

        activations = self.forward(inputs)

        prediction = activations[-1][0]

        deltas = [None] * len(self.weights)

        deltas[-1] = [prediction - target]

        for layer in range(
            len(self.weights) - 2, -1, -1
        ):

            current = activations[layer + 1]

            next_weights = self.weights[layer + 1]

            next_deltas = deltas[layer + 1]

            deltas[layer] = []

            for neuron, activation in enumerate(current):

                error = sum(
                    next_weights[j][neuron]
                    * next_deltas[j]
                    for j in range(len(next_deltas))
                )

                delta = (
                    error
                    * activation
                    * (1 - activation)
                )

                deltas[layer].append(delta)

        for layer in range(len(self.weights)):

            previous = activations[layer]

            for neuron in range(
                len(self.weights[layer])
            ):

                delta = deltas[layer][neuron]

                for connection in range(len(previous)):

                    gradient = (
                        delta * previous[connection]
                    )

                    self.weights[layer][neuron][connection] -= (
                        self.learning_rate * gradient
                    )

                self.biases[layer][neuron] -= (
                    self.learning_rate * delta
                )

        return self.loss(prediction, target)

    def evaluate(self, dataset):

        if not dataset:
            raise ValueError("Dataset is empty")

        total_loss = 0.0
        correct = 0

        for inputs, target in dataset:

            prediction = self.predict(inputs)

            total_loss += self.loss(prediction, target)

            classification = int(prediction >= 0.5)

            if classification == target:
                correct += 1

        return {
            "loss": total_loss / len(dataset),
            "accuracy": correct / len(dataset),
            "samples": len(dataset)
        }

    def parameter_count(self):

        return (
            sum(
                len(row)
                for layer in self.weights
                for row in layer
            )
            + sum(len(layer) for layer in self.biases)
        )

    def save(self, filename):

        path = Path(filename)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary = path.with_suffix(".tmp")

        model = {
            "format_version": 1,
            "architecture": self.architecture,
            "learning_rate": self.learning_rate,
            "weights": self.weights,
            "biases": self.biases
        }

        temporary.write_text(
            json.dumps(model, indent=2, allow_nan=False),
            encoding="utf-8"
        )

        os.replace(temporary, path)

    @classmethod
    def load(cls, filename):

        path = Path(filename)

        if path.stat().st_size > 1000000:
            raise ValueError("Model file too large")

        model = json.loads(
            path.read_text(encoding="utf-8")
        )

        if model["format_version"] != 1:
            raise ValueError("Unknown model format")

        network = cls(
            model["architecture"],
            model["learning_rate"]
        )

        weights = model["weights"]
        biases = model["biases"]

        if (
            len(weights) != len(network.weights)
            or len(biases) != len(network.biases)
        ):
            raise ValueError("Invalid model layers")

        for i in range(len(weights)):

            if (
                len(weights[i]) != len(network.weights[i])
                or len(biases[i]) != len(network.biases[i])
            ):
                raise ValueError("Invalid model dimensions")

            for j in range(len(weights[i])):

                if len(weights[i][j]) != len(
                    network.weights[i][j]
                ):
                    raise ValueError("Invalid weight dimensions")

                for value in weights[i][j]:

                    if not math.isfinite(value):
                        raise ValueError("Invalid weight")

            for value in biases[i]:

                if not math.isfinite(value):
                    raise ValueError("Invalid bias")

        network.weights = weights
        network.biases = biases

        return network
