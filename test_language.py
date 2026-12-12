import tempfile

from pathlib import Path
from unittest.mock import patch

from core.tokenizer import Tokenizer
from core.vocabulary import Vocabulary
from core.semantics import SemanticEngine
from core.language import LanguageIntelligence
from core.language_neural import LanguageClassifier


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
            "core.vocabulary.VOCABULARY_FILE",
            root / "vocabulary.json"
        ), patch(
            "core.language_neural.EXAMPLES_FILE",
            root / "examples.json"
        ), patch(
            "core.language_neural.MODEL_FILE",
            root / "model.json"
        ):

            tokenizer = Tokenizer()
            semantics = SemanticEngine()
            vocabulary = Vocabulary()
            language = LanguageIntelligence()
            classifier = LanguageClassifier()

            assert tokenizer.tokenize(
                "Hello, AEGIS!"
            ) == ["hello", "aegis"]

            print("1. Tokenization: PASSED")

            assert tokenizer.normalize(
                "What's your name?"
            ) == "what is your name?"

            print("2. Normalization: PASSED")

            assert "plant" in tokenizer.keywords(
                "The plants"
            )

            print("3. Word normalization: PASSED")

            assert tokenizer.analyze(
                "What is energy?"
            )["question"]

            print("4. Question detection: PASSED")

            assert tokenizer.analyze(
                "Do not research"
            )["negation"]

            print("5. Negation detection: PASSED")

            assert semantics.identify_intent(
                "Hello"
            )["intent"] == "greeting"

            print("6. Intent recognition: PASSED")

            assert semantics.analyze(
                "What is solar energy?"
            )["topic"] == "Clean energy"

            print("7. Semantic topic detection: PASSED")

            assert semantics.analyze(
                "Tell me more",
                "Clean energy"
            )["context_used"]

            print("8. Conversation context: PASSED")

            assert language.respond(
                "Who are you?"
            )["intent"] == "identity"

            print("9. Identity response: PASSED")

            assert language.respond(
                "What is your mission?"
            )["intent"] == "mission"

            print("10. Mission response: PASSED")

            result = language.respond(
                "What is solar energy?"
            )

            assert result["evidence"] == []

            assert "insufficient" in result[
                "response"
            ].lower()

            print("11. Missing knowledge handling: PASSED")

            language.memory.remember(
                "Clean energy",
                "Solar panels convert sunlight into electricity.",
                source="isolated test",
                confidence=0.8
            )

            result = language.respond(
                "Explain solar energy"
            )

            assert len(result["evidence"]) == 1

            print("12. Knowledge retrieval: PASSED")

            result = language.respond(
                "Research solar energy"
            )

            assert not result[
                "network_access_performed"
            ]

            print("13. Research approval boundary: PASSED")

            assert vocabulary.learn(
                "solar energy"
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("14. Vocabulary authorization: PASSED")

            result = vocabulary.learn(
                "solar energy",
                operator_enabled=True
            )

            assert result["vocabulary_size"] == 2

            print("15. Vocabulary learning: PASSED")

            assert Vocabulary().lookup(
                "solar"
            )["frequency"] == 1

            print("16. Vocabulary persistence: PASSED")

            assert classifier.predict(
                "Hello"
            )["status"] == "UNTRAINED"

            print("17. Untrained classifier: PASSED")

            assert classifier.record_example(
                "Hello AEGIS",
                "greeting"
            )["status"] == "AUTHORIZATION_REQUIRED"

            print("18. Training example authorization: PASSED")

            result = classifier.record_example(
                "Hello AEGIS",
                "greeting",
                operator_enabled=True
            )

            assert result["status"] == "RECORDED"

            print("19. Example storage: PASSED")

            assert classifier.record_example(
                "Hello AEGIS",
                "greeting",
                operator_enabled=True
            )["status"] == "DUPLICATE"

            print("20. Duplicate protection: PASSED")

            assert classifier.train(
                operator_enabled=True
            )["status"] == "INSUFFICIENT_EXAMPLES"

            print("21. Premature training blocked: PASSED")

            # Synthetic examples for isolated tests only.

            groups = {
                "greeting": "hello greetings",
                "farewell": "goodbye farewell",
                "mission": "mission purpose"
            }

            for intent, phrase in groups.items():

                for index in range(20):

                    classifier.record_example(
                        f"{phrase} sample {index}",
                        intent,
                        operator_enabled=True
                    )

            assert classifier.readiness()["ready"]

            print("22. Training readiness: PASSED")

            result = classifier.train(
                epochs=100,
                operator_enabled=True
            )

            assert result["status"] == "COMPLETED"

            print("23. Neural language training: PASSED")

            assert (
                result["final_validation"]["loss"]
                < result["initial_validation"]["loss"]
            )

            print("24. Learning improvement: PASSED")

            prediction = LanguageClassifier().predict(
                "hello greetings"
            )

            assert prediction["status"] == "PREDICTED"
            assert prediction["intent"] == "greeting"

            print("25. Saved model prediction: PASSED")

            assert abs(
                sum(
                    item["score"]
                    for item in prediction["predictions"]
                ) - 1.0
            ) < 1e-9

            print("26. Probability normalization: PASSED")

            language.ethics.emergency_shutdown()

            assert language.respond(
                "Hello"
            )["status"] == "STOPPED"

            assert classifier.train(
                operator_enabled=True
            )["status"] == "STOPPED"

            print("27. Emergency shutdown: PASSED")

            print("=" * 55)
            print("ALL LANGUAGE INTELLIGENCE TESTS PASSED")
            print("=" * 55)


if __name__ == "__main__":
    main()
