import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from core.reasoning import ReasoningEngine


with tempfile.TemporaryDirectory() as directory:

    folder = Path(directory)

    with patch(
        "core.memory.DATA_DIR", folder
    ), patch(
        "core.memory.KNOWLEDGE_FILE",
        folder / "knowledge.json"
    ):

        aegis = ReasoningEngine()

        print("=" * 50)
        print("AEGIS INDEPENDENT REASONING TEST")
        print("=" * 50)

        # TEST 1: Logical inference

        aegis.add_fact(
            "Oak", "is_a", "Tree",
            topic="Biology",
            confidence=0.95
        )

        aegis.add_fact(
            "Tree", "is_a", "Plant",
            topic="Biology",
            confidence=0.95
        )

        # TEST 2: Property inheritance

        aegis.add_fact(
            "Plant",
            "has_property",
            "Living organism",
            topic="Biology",
            confidence=0.95
        )

        # TEST 3: Contradiction detection

        aegis.add_fact(
            "Sample A",
            "has_property",
            "Contaminated",
            topic="Water",
            source="Test source A",
            confidence=0.8
        )

        aegis.add_fact(
            "Sample A",
            "has_property",
            "Contaminated",
            topic="Water",
            source="Test source B",
            confidence=0.7,
            negative=True
        )

        # TEST 4: Hypothesis generation
        # These are illustrative input claims.

        aegis.add_fact(
            "Exercise",
            "associated_with",
            "Better sleep",
            topic="Human health",
            confidence=0.8
        )

        aegis.add_fact(
            "Better sleep",
            "associated_with",
            "Improved concentration",
            topic="Human health",
            confidence=0.8
        )

        report = aegis.think("Biology")

        assert any(
            fact["subject"] == "oak"
            and fact["relation"] == "is_a"
            and fact["object"] == "plant"
            for fact in report["conclusions"]
        ), "Classification inference failed"

        assert any(
            fact["subject"] == "oak"
            and fact["relation"] == "has_property"
            and fact["object"] == "living organism"
            for fact in report["conclusions"]
        ), "Property inference failed"

        assert report["contradictions"], (
            "Contradiction detection failed"
        )

        assert report["hypotheses"], (
            "Hypothesis generation failed"
        )

        print("\nGENERATED CONCLUSIONS:")

        for fact in report["conclusions"]:
            print(
                fact["subject"],
                fact["relation"],
                fact["object"]
            )

        print("\nDETECTED CONTRADICTIONS:")

        for conflict in report["contradictions"]:
            print(conflict["claim"])

        print("\nGENERATED HYPOTHESES:")

        for hypothesis in report["hypotheses"]:
            print(hypothesis["statement"])

        print("\nRESEARCH QUESTIONS:")

        for question in report["research_questions"]:
            print(question)

        print("\nALL REASONING TESTS PASSED")
