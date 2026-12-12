import tempfile

from pathlib import Path
from unittest.mock import patch

from core.neural import NeuralNetwork
from core.neural_training import NeuralTrainer, xor_dataset


network = NeuralNetwork()

print("=" * 50)
print("AEGIS NEURAL INTELLIGENCE TEST")
print("=" * 50)

assert network.architecture == [8, 10, 6, 1]
print("1. Neural architecture: PASSED")

assert network.parameter_count() == 163
print("2. Trainable parameters: PASSED")

assert network.sigmoid(0) == 0.5
print("3. Activation function: PASSED")

prediction = network.predict([0] * 8)

assert 0 < prediction < 1
print("4. Forward propagation: PASSED")

try:

    network.predict([0, 1])

except ValueError:

    print("5. Invalid inputs rejected: PASSED")

else:

    raise AssertionError("Invalid inputs accepted")

with tempfile.TemporaryDirectory() as directory:

    folder = Path(directory)

    with patch(
        "core.neural_training.MODEL_FILE",
        folder / "neural_model.json"
    ), patch(
        "core.neural_training.HISTORY_FILE",
        folder / "neural_history.json"
    ), patch(
        "core.ethics.DATA_DIR",
        folder
    ):

        trainer = NeuralTrainer()

        result = trainer.train(10)

        assert result["status"] == "AUTHORIZATION_REQUIRED"

        print("6. Training authorization: PASSED")

        result = trainer.train(
            epochs=100000,
            operator_enabled=True
        )

        assert result["status"] == "INVALID_LIMIT"

        print("7. Training resource limits: PASSED")

        result = trainer.train(
            epochs=5000,
            operator_enabled=True
        )

        assert result["status"] == "COMPLETED"

        print("8. Backpropagation training: PASSED")

        assert (
            result["final_metrics"]["loss"]
            < result["initial_metrics"]["loss"]
        )

        print("9. Prediction error reduced: PASSED")

        assert result["final_metrics"]["accuracy"] == 1.0

        print("10. XOR learning: PASSED")

        assert trainer.model_file.exists()

        print("11. Neural memory saved: PASSED")

        restored = NeuralTrainer()

        for inputs, target in xor_dataset():

            assert abs(
                restored.network.predict(inputs)
                - trainer.network.predict(inputs)
            ) < 1e-12

        print("12. Neural memory restored: PASSED")

        assert len(restored.history()) > 0

        print("13. Training history preserved: PASSED")

        trainer.ethics.emergency_shutdown()

        result = trainer.train(
            epochs=10,
            operator_enabled=True
        )

        assert result["status"] == "STOPPED"

        print("14. Emergency shutdown: PASSED")

print("=" * 50)
print("ALL NEURAL INTELLIGENCE TESTS PASSED")
print("=" * 50)
