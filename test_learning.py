import tempfile
from pathlib import Path
from unittest.mock import patch

from core.learning import LearningEngine


with tempfile.TemporaryDirectory() as directory:

    folder = Path(directory)

    with patch(
        "core.memory.DATA_DIR",
        folder
    ), patch(
        "core.memory.KNOWLEDGE_FILE",
        folder / "knowledge.json"
    ), patch(
        "core.learning.LEARNING_FILE",
        folder / "learning_history.json"
    ):

        aegis = LearningEngine()

        print("=" * 50)
        print("AEGIS ADAPTIVE LEARNING TEST")
        print("=" * 50)

        # TEST 1: Memory creation

        entry = aegis.memory.remember(
            "Clean water",
            "Test observation about water.",
            "Test source",
            0.5
        )

        entry_id = entry["id"]

        print("\nInitial confidence: 0.50")

        # TEST 2: Positive feedback

        aegis.process_feedback(
            topic="Clean water",
            successful=True,
            explanation="Reviewed test feedback",
            entry_id=entry_id
        )

        updated = next(
            item
            for item in aegis.memory.load()
            if item["id"] == entry_id
        )

        assert updated["confidence"] == 0.55

        print(
            "Positive feedback:",
            updated["confidence"]
        )

        # TEST 3: Negative feedback

        aegis.process_feedback(
            topic="Clean water",
            successful=False,
            explanation="Test correction needed",
            entry_id=entry_id
        )

        updated = next(
            item
            for item in aegis.memory.load()
            if item["id"] == entry_id
        )

        assert updated["confidence"] == 0.495

        print(
            "Negative feedback:",
            updated["confidence"]
        )

        # TEST 4: Knowledge correction

        corrected = aegis.correct_knowledge(
            entry_id=entry_id,
            corrected_information=(
                "Corrected test observation."
            ),
            reason="Testing knowledge correction",
            confidence=0.8
        )

        assert corrected["information"] == (
            "Corrected test observation."
        )

        print("\nKnowledge correction: PASSED")

        # TEST 5: Research prioritization

        priorities = (
            aegis.prioritize_research()
        )

        assert len(priorities) > 0

        assert priorities == sorted(
            priorities,
            key=lambda item: item["priority"],
            reverse=True
        )

        print("\nRESEARCH PRIORITIES:")

        for item in priorities:

            print(
                item["topic"],
                item["priority"]
            )

        # TEST 6: Knowledge gap detection

        gaps = (
            aegis.identify_knowledge_gaps()
        )

        assert len(gaps) > 0

        print(
            "\nKnowledge gaps:",
            len(gaps)
        )

        # TEST 7: Performance evaluation

        performance = (
            aegis.evaluate_performance()
        )

        assert performance[
            "total_feedback"
        ] == 2

        assert performance[
            "review_success_rate"
        ] == 50.0

        assert performance[
            "knowledge_corrections"
        ] == 1

        print(
            "\nReviewed success rate:",
            performance[
                "review_success_rate"
            ]
        )

        # TEST 8: Complete learning cycle

        report = aegis.learn("Clean water")

        assert report["performance"][
            "completed_learning_cycles"
        ] == 1

        print(
            "\nLearning strategy:",
            report["summary"]["strategy"]["mode"]
        )

        # TEST 9: Persistent learning history

        restarted = LearningEngine()

        assert restarted.evaluate_performance()[
            "total_feedback"
        ] == 2

        assert restarted.evaluate_performance()[
            "completed_learning_cycles"
        ] == 1

        print("Persistent learning: PASSED")

        print("\nALL LEARNING TESTS PASSED")
