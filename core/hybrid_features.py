import math

from config import RESEARCH_TOPICS, MISSION_WEIGHTS
from core.memory import Memory
from core.learning import LearningEngine
from core.reasoning import ReasoningEngine


FEATURE_NAMES = (
    "mission_importance",
    "knowledge_gap",
    "uncertainty",
    "error_rate",
    "knowledge_volume",
    "contradictions",
    "novelty",
    "symbolic_priority"
)


def clamp(value):
    value = float(value)

    if not math.isfinite(value):
        raise ValueError("Invalid feature value")

    return max(0.0, min(1.0, value))


class HybridFeatures:

    def __init__(self):
        self.memory = Memory()
        self.learning = LearningEngine()
        self.reasoning = ReasoningEngine()

    def extract(self, topic):

        if topic not in RESEARCH_TOPICS:
            raise ValueError("Unknown research topic")

        observations = self.memory.recall(topic)

        priority = self.learning.calculate_priority(
            topic
        )

        report = self.reasoning.analyze(topic)

        count = len(observations)

        contradictions = len(
            report.get("contradictions", [])
        )

        mission = MISSION_WEIGHTS.get(topic, 50)

        features = {
            "mission_importance": clamp(
                mission / 100
            ),

            "knowledge_gap": clamp(
                priority["knowledge_gap"]
            ),

            "uncertainty": clamp(
                priority["uncertainty"]
            ),

            "error_rate": clamp(
                priority["error_rate"]
            ),

            "knowledge_volume": clamp(
                count / 100
            ),

            "contradictions": clamp(
                contradictions / 10
            ),

            "novelty": clamp(
                1 / (1 + count)
            ),

            "symbolic_priority": clamp(
                priority["priority"] / 100
            )
        }

        vector = [
            features[name]
            for name in FEATURE_NAMES
        ]

        return {
            "topic": topic,
            "features": features,
            "vector": vector,
            "observations": count,
            "contradictions": contradictions,
            "symbolic_priority": priority["priority"],
            "limitations": [
                "Features are heuristic estimates.",
                "Novelty uses observation count.",
                "Contradictions may include global facts.",
                "Features do not establish factual truth."
            ]
        }
