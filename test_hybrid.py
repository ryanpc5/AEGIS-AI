import tempfile

from pathlib import Path
from unittest.mock import patch

from config import RESEARCH_TOPICS
from core.hybrid import HybridIntelligence
from core.hybrid_features import FEATURE_NAMES


def main():

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder)

        with patch(
            "core.memory.DATA_DIR", root
        ), patch(
            "core.memory.KNOWLEDGE_FILE",
            root / "knowledge.json"
        ), patch(
            "core.learning.LEARNING_FILE",
            root / "learning.json"
        ), patch(
            "core.ethics.DATA_DIR", root
        ), patch(
            "core.hybrid.MODEL_FILE",
            root / "hybrid_model.json"
        ), patch(
            "core.hybrid.EXAMPLES_FILE",
            root / "examples.json"
        ), patch(
            "core.hybrid.HISTORY_FILE",
            root / "history.json"
        ):

            hybrid = HybridIntelligence()

            assert hybrid.network.architecture == [
                8, 16, 8, 1
            ]

            print("1. Architecture: PASSED")

            assert hybrid.network.parameter_count() == 289

            print("2. Parameter count: PASSED")

            topic = RESEARCH_TOPICS[0]

            features = hybrid.extractor.extract(
                topic
            )

            assert len(features["vector"]) == 8

            print("3. Feature extraction: PASSED")

            assert all(
                0 <= value <= 1
                for value in features["vector"]
            )

            print("4. Feature normalization: PASSED")

            assert len(FEATURE_NAMES) == 8

            print("5. Feature definitions: PASSED")

            result = hybrid.recommend(topic)

            assert result["status"] == "ANALYZED"

            print("6. Symbolic integration: PASSED")

            assert result["neural_weight"] == 0

            assert (
                result["hybrid_priority"]
                == result["symbolic_priority"]
            )

            print("7. Untrained model isolation: PASSED")

            ranked = hybrid.rank_topics()

            assert len(
                ranked["recommendations"]
            ) == len(RESEARCH_TOPICS)

            print("8. Research ranking: PASSED")

            result = hybrid.record_feedback(
                topic, True
            )

            assert result["status"] == (
                "AUTHORIZATION_REQUIRED"
            )

            print("9. Feedback authorization: PASSED")

            result = hybrid.record_feedback(
                topic,
                True,
                operator_enabled=True
            )

            assert result["status"] == "RECORDED"

            print("10. Feedback storage: PASSED")

            result = hybrid.record_feedback(
                topic,
                True,
                operator_enabled=True
            )

            assert result["status"] == "DUPLICATE"

            print("11. Duplicate protection: PASSED")

            result = hybrid.train(
                epochs=100,
                operator_enabled=True
            )

            assert result["status"] == (
                "INSUFFICIENT_EXAMPLES"
            )

            print("12. Training readiness: PASSED")

            result = hybrid.train(
                epochs=999999,
                operator_enabled=True
            )

            assert result["status"] == (
                "INVALID_LIMIT"
            )

            print("13. Resource limits: PASSED")

            result = hybrid.train(epochs=100)

            assert result["status"] == (
                "AUTHORIZATION_REQUIRED"
            )

            print("14. Training authorization: PASSED")

            # Synthetic examples for isolated testing only.

            examples = []

            for i in range(40):

                label = i % 2

                vector = [
                    float(label),
                    i / 40,
                    0.5,
                    0.0,
                    0.2,
                    0.0,
                    0.5,
                    0.7
                ]

                examples.append({
                    "topic": RESEARCH_TOPICS[
                        i % len(RESEARCH_TOPICS)
                    ],
                    "vector": vector,
                    "target": label
                })

            import json

            hybrid.examples_file.write_text(
                json.dumps(examples)
            )

            assert hybrid.training_readiness()[
                "ready"
            ]

            print("15. Reviewed dataset structure: PASSED")

            result = hybrid.train(
                epochs=100,
                operator_enabled=True
            )

            assert result["status"] == "COMPLETED"

            print("16. Neural training: PASSED")

            assert hybrid.model_file.exists()

            print("17. Model persistence: PASSED")

            assert (
                result["training_samples"]
                + result["validation_samples"]
                == 40
            )

            print("18. Dataset separation: PASSED")

            restored = HybridIntelligence()

            assert restored.status()["model_saved"]

            print("19. Model restoration: PASSED")

            hybrid.ethics.emergency_shutdown()

            assert hybrid.train(
                epochs=10,
                operator_enabled=True
            )["status"] == "STOPPED"

            assert hybrid.recommend(
                topic
            )["status"] == "STOPPED"

            print("20. Emergency shutdown: PASSED")

            print("=" * 50)
            print("ALL HYBRID INTELLIGENCE TESTS PASSED")
            print("=" * 50)


if __name__ == "__main__":
    main()
