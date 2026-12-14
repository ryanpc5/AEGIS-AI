import unittest

from core.semantics import SemanticEngine


QUESTIONS = [
    ("What is gravity?", "Scientific advancement"),
    ("What is artificial intelligence?", "Scientific advancement"),
    ("Explain quantum mechanics.", "Scientific advancement"),
    ("What is a black hole?", "Scientific advancement"),
    ("Explain general relativity.", "Scientific advancement"),
    ("What is calculus?", "Scientific advancement"),
    ("What are molecules?", "Scientific advancement"),
    ("Explain computer science.", "Scientific advancement"),
    ("What is cancer?", "Human health"),
    ("How does the human brain work?", "Human health"),
    ("What is the immune system?", "Human health"),
    ("What is diabetes?", "Human health"),
    ("What is solar energy?", "Clean energy"),
    ("Explain nuclear fusion.", "Clean energy"),
    ("How do solar panels work?", "Clean energy"),
    ("What is a fuel cell?", "Clean energy"),
    ("How can plants grow faster?", "Food security"),
    ("Explain seed germination.", "Food security"),
    ("What is hydroponics?", "Food security"),
    ("What is drinking water?", "Clean water"),
    ("Explain water purification.", "Clean water"),
    ("What is desalination?", "Clean water"),
    ("How can we improve education?", "Education"),
    ("Explain teaching methods.", "Education"),
    ("What is climate change?", "Environmental protection"),
    ("What is biodiversity?", "Environmental protection"),
    ("How can we prevent natural disasters?", "Disaster prevention"),
    ("What are earthquakes?", "Disaster prevention"),
    ("What are human rights?", "Human cooperation"),
    ("How can we achieve world peace?", "Human cooperation"),
]


class SemanticV2Tests(unittest.TestCase):

    def setUp(self):
        self.engine = SemanticEngine()

    def test_scientific_questions(self):

        for question, expected in QUESTIONS:

            with self.subTest(question=question):

                result = self.engine.analyze(question)

                self.assertEqual(
                    result["topic"],
                    expected
                )

    def test_unknown_topic(self):

        result = self.engine.analyze(
            "What is zorbax?"
        )

        self.assertIsNone(result["topic"])

    def test_follow_up(self):

        result = self.engine.analyze(
            "Tell me more",
            previous_topic="Clean energy"
        )

        self.assertEqual(
            result["topic"],
            "Clean energy"
        )

        self.assertTrue(result["context_used"])

    def test_identity(self):

        result = self.engine.analyze(
            "What is your name?"
        )

        self.assertEqual(
            result["intent"],
            "identity"
        )

    def test_greeting(self):

        result = self.engine.analyze("Hello")

        self.assertEqual(
            result["intent"],
            "greeting"
        )

    def test_mission(self):

        result = self.engine.analyze(
            "What is your mission?"
        )

        self.assertEqual(
            result["intent"],
            "mission"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
