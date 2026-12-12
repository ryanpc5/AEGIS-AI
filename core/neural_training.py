import json
import os
import random
import time

from pathlib import Path
from datetime import datetime, timezone

from config import DATA_DIR
from core.neural import NeuralNetwork
from core.ethics import EthicsEngine


MODEL_FILE = DATA_DIR / "neural_model.json"
HISTORY_FILE = DATA_DIR / "neural_history.json"


def xor_dataset():

    return [
        ([0, 0, 0, 0, 0, 0, 0, 0], 0),
        ([0, 1, 0, 0, 0, 0, 0, 0], 1),
        ([1, 0, 0, 0, 0, 0, 0, 0], 1),
        ([1, 1, 0, 0, 0, 0, 0, 0], 0)
    ]


class NeuralTrainer:

    def __init__(self):

        self.ethics = EthicsEngine()

        self.model_file = Path(MODEL_FILE)
        self.history_file = Path(HISTORY_FILE)

        if self.model_file.exists():

            self.network = NeuralNetwork.load(
                self.model_file
            )

            if self.network.architecture != [8, 10, 6, 1]:
                raise ValueError("Unexpected model architecture")

        else:

            self.network = NeuralNetwork(
                architecture=(8, 10, 6, 1),
                learning_rate=0.3
            )

    def history(self):

        if not self.history_file.exists():
            return []

        return json.loads(
            self.history_file.read_text(
                encoding="utf-8"
            )
        )

    def save_history(self, history):

        self.history_file.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary = self.history_file.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(history[-1000:], indent=2),
            encoding="utf-8"
        )

        os.replace(temporary, self.history_file)

    def train(
        self,
        epochs=3000,
        operator_enabled=False
    ):

        if operator_enabled is not True:

            return {"status": "AUTHORIZATION_REQUIRED"}

        if type(epochs) is not int or not 1 <= epochs <= 5000:

            return {"status": "INVALID_LIMIT"}

        if self.ethics.is_shutdown():

            return {"status": "STOPPED"}

        dataset = xor_dataset()

        rng = random.Random(42)

        initial = self.network.evaluate(dataset)

        history = self.history()

        deadline = time.monotonic() + 120

        completed = 0

        for epoch in range(1, epochs + 1):

            if (
                self.ethics.is_shutdown()
                or time.monotonic() >= deadline
            ):
                break

            samples = dataset.copy()

            rng.shuffle(samples)

            for inputs, target in samples:

                self.network.train_sample(
                    inputs,
                    target
                )

            completed = epoch

            if epoch == 1 or epoch % 100 == 0:

                metrics = self.network.evaluate(dataset)

                history.append({
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "epoch": epoch,
                    "loss": metrics["loss"],
                    "accuracy": metrics["accuracy"]
                })

        final = self.network.evaluate(dataset)

        stopped = self.ethics.is_shutdown()

        if not stopped:

            self.network.save(self.model_file)

            self.save_history(history)

        return {
            "system": "AEGIS AI",
            "module": "Neural intelligence",
            "task": "XOR demonstration",
            "status": (
                "STOPPED" if stopped
                else "COMPLETED" if completed == epochs
                else "TIME_LIMIT"
            ),
            "epochs_completed": completed,
            "initial_metrics": initial,
            "final_metrics": final,
            "parameters": self.network.parameter_count(),
            "model_saved": not stopped,
            "external_ai_used": False
        }

    def predictions(self):

        return [
            {
                "inputs": inputs[:2],
                "expected": target,
                "prediction": self.network.predict(inputs),
                "classification": int(
                    self.network.predict(inputs) >= 0.5
                )
            }
            for inputs, target in xor_dataset()
        ]

    def status(self):

        return {
            "architecture": self.network.architecture,
            "parameters": self.network.parameter_count(),
            "model_saved": self.model_file.exists(),
            "shutdown_active": self.ethics.is_shutdown(),
            "metrics": self.network.evaluate(xor_dataset()),
            "predictions": self.predictions(),
            "history": self.history()
        }
