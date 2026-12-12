import json
import os
import math
import threading

from datetime import datetime, timezone
from uuid import uuid4

from config import (
    LEARNING_FILE,
    RESEARCH_TOPICS
)

from core.memory import Memory, LOCK
from core.reasoning import ReasoningEngine


LEARNING_LOCK = threading.RLock()


class LearningEngine:

    def __init__(self):

        self.memory = Memory()
        self.reasoning = ReasoningEngine()

        self.learning_rate = 0.10

        LEARNING_FILE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with LEARNING_LOCK:

            if (
                not LEARNING_FILE.exists()
                or not LEARNING_FILE.read_text().strip()
            ):
                self.save_history([])

    # MODULE 1: PERMANENT LEARNING HISTORY

    def timestamp(self):
        return datetime.now(
            timezone.utc
        ).isoformat()

    def load_history(self):

        with LEARNING_LOCK:

            with open(
                LEARNING_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                history = json.load(file)

                if not isinstance(history, list):
                    raise ValueError(
                        "Invalid learning history"
                    )

                return history

    def save_history(self, history):

        with LEARNING_LOCK:

            temporary = LEARNING_FILE.with_suffix(
                ".tmp"
            )

            with open(
                temporary,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    history,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            os.replace(
                temporary,
                LEARNING_FILE
            )

    def record_event(self, event_type, details):

        with LEARNING_LOCK:

            history = self.load_history()

            event = {
                "id": str(uuid4()),
                "type": event_type,
                "timestamp": self.timestamp(),
                "details": details
            }

            history.append(event)

            self.save_history(history)

            return event

    # MODULE 2: FEEDBACK PROCESSING

    def process_feedback(
        self,
        topic,
        successful,
        explanation="",
        entry_id=None
    ):

        if not isinstance(successful, bool):
            raise ValueError(
                "successful must be True or False"
            )

        feedback = {
            "topic": topic,
            "successful": successful,
            "explanation": explanation,
            "entry_id": entry_id,
            "confidence_change": 0.0
        }

        # Only authorized, reviewed feedback
        # should be submitted to this method.

        if entry_id is not None:

            with LOCK:

                knowledge = self.memory.load()

                target = next(
                    (
                        entry for entry in knowledge
                        if entry["id"] == entry_id
                    ),
                    None
                )

                if target is None:
                    raise ValueError(
                        "Memory entry not found"
                    )

                old_confidence = float(
                    target.get("confidence", 0.5)
                )

                if successful:

                    change = (
                        self.learning_rate
                        * (1.0 - old_confidence)
                    )

                else:

                    change = (
                        -self.learning_rate
                        * old_confidence
                    )

                new_confidence = max(
                    0.0,
                    min(
                        1.0,
                        old_confidence + change
                    )
                )

                target["confidence"] = round(
                    new_confidence, 4
                )

                target["last_reviewed"] = (
                    self.timestamp()
                )

                self.memory.save(knowledge)

                feedback["confidence_change"] = (
                    round(
                        new_confidence
                        - old_confidence,
                        4
                    )
                )

        return self.record_event(
            "feedback",
            feedback
        )

    # MODULE 3: KNOWLEDGE CORRECTION

    def correct_knowledge(
        self,
        entry_id,
        corrected_information,
        reason,
        source="reviewed correction",
        confidence=0.5
    ):

        if not corrected_information.strip():
            raise ValueError(
                "Correction cannot be empty"
            )

        if not reason.strip():
            raise ValueError(
                "A correction reason is required"
            )

        confidence = float(confidence)

        if (
            not math.isfinite(confidence)
            or not 0 <= confidence <= 1
        ):
            raise ValueError(
                "Confidence must be between 0 and 1"
            )

        with LOCK:

            knowledge = self.memory.load()

            for entry in knowledge:

                if entry["id"] != entry_id:
                    continue

                old_information = entry[
                    "information"
                ]

                # Preserve structured facts used
                # by the reasoning engine.

                try:
                    previous = json.loads(
                        old_information
                    )
                except (ValueError, TypeError):
                    previous = None

                if (
                    isinstance(previous, dict)
                    and previous.get("type") == "fact"
                ):

                    try:
                        replacement = json.loads(
                            corrected_information
                        )
                    except (ValueError, TypeError):
                        raise ValueError(
                            "Structured facts require "
                            "a JSON fact correction"
                        )

                    if (
                        not isinstance(
                            replacement, dict
                        )
                        or replacement.get("type")
                        != "fact"
                        or not all(
                            isinstance(
                                replacement.get(key),
                                str
                            )
                            and replacement[key].strip()
                            for key in [
                                "subject",
                                "relation",
                                "object"
                            ]
                        )
                        or not isinstance(
                            replacement.get(
                                "negative", False
                            ),
                            bool
                        )
                    ):
                        raise ValueError(
                            "Invalid structured fact"
                        )

                    for key in [
                        "subject",
                        "relation",
                        "object"
                    ]:
                        replacement[key] = (
                            self.reasoning.normalize(
                                replacement[key]
                            )
                        )

                    corrected_information = (
                        json.dumps(
                            replacement,
                            sort_keys=True
                        )
                    )

                previous_entry = dict(entry)

                entry["information"] = (
                    corrected_information
                )

                entry["source"] = source
                entry["confidence"] = confidence

                entry["last_corrected"] = (
                    self.timestamp()
                )

                self.memory.save(knowledge)

                self.record_event(
                    "knowledge_correction",
                    {
                        "entry_id": entry_id,
                        "topic": entry["topic"],
                        "previous_entry": previous_entry,
                        "new_information":
                            corrected_information,
                        "reason": reason,
                        "source": source
                    }
                )

                return entry

        raise ValueError(
            "Memory entry not found"
        )

    # MODULE 4: RESEARCH PRIORITIZATION

    def calculate_priority(self, topic):

        observations = self.memory.recall(topic)

        history = self.load_history()

        feedback = [
            event["details"]
            for event in history
            if event["type"] == "feedback"
            and event["details"].get(
                "topic", ""
            ).lower() == topic.lower()
        ]

        failures = sum(
            not item["successful"]
            for item in feedback
        )

        knowledge_gap = (
            1.0 / (1.0 + len(observations))
        )

        if observations:

            average_confidence = sum(
                float(
                    item.get("confidence", 0.5)
                )
                for item in observations
            ) / len(observations)

            uncertainty = (
                1.0 - average_confidence
            )

        else:

            uncertainty = 1.0

        error_rate = (
            failures / len(feedback)
            if feedback
            else 0.0
        )

        priority = (
            0.45 * knowledge_gap
            + 0.35 * uncertainty
            + 0.20 * error_rate
        )

        return {
            "topic": topic,
            "priority": round(
                priority * 100, 2
            ),
            "observations": len(observations),
            "knowledge_gap": round(
                knowledge_gap, 4
            ),
            "uncertainty": round(
                uncertainty, 4
            ),
            "error_rate": round(
                error_rate, 4
            )
        }

    def prioritize_research(self):

        priorities = [
            self.calculate_priority(topic)
            for topic in RESEARCH_TOPICS
        ]

        return sorted(
            priorities,
            key=lambda item: item["priority"],
            reverse=True
        )

    # MODULE 5: KNOWLEDGE GAP DETECTION

    def identify_knowledge_gaps(self):

        gaps = []

        for topic in RESEARCH_TOPICS:

            observations = self.memory.recall(
                topic
            )

            if not observations:

                gaps.append({
                    "topic": topic,
                    "severity": "High",
                    "reason":
                        "No stored observations",
                    "recommended_action":
                        "Collect reliable evidence"
                })

                continue

            uncertain = [
                item for item in observations
                if item.get("confidence", 0.5)
                < 0.5
            ]

            if uncertain:

                gaps.append({
                    "topic": topic,
                    "severity": "Moderate",
                    "reason": (
                        f"{len(uncertain)} "
                        "low-confidence observations"
                    ),
                    "recommended_action":
                        "Review independent evidence"
                })

        return gaps

    # MODULE 6: PERFORMANCE EVALUATION

    def evaluate_performance(self):

        history = self.load_history()

        feedback = [
            event["details"]
            for event in history
            if event["type"] == "feedback"
        ]

        successful = sum(
            item["successful"]
            for item in feedback
        )

        unsuccessful = (
            len(feedback) - successful
        )

        corrections = sum(
            event["type"]
            == "knowledge_correction"
            for event in history
        )

        cycles = sum(
            event["type"] == "learning_cycle"
            for event in history
        )

        success_rate = (
            round(
                successful / len(feedback)
                * 100,
                2
            )
            if feedback
            else None
        )

        return {
            "total_feedback": len(feedback),
            "successful_reviews": successful,
            "unsuccessful_reviews": unsuccessful,
            "review_success_rate": success_rate,
            "knowledge_corrections": corrections,
            "completed_learning_cycles": cycles,
            "stored_observations":
                self.memory.count(),
            "total_learning_events":
                len(history)
        }

    # MODULE 7: LEARNING TREND ANALYSIS

    def learning_trend(self, window=10):

        if window < 1:
            raise ValueError(
                "Window must be positive"
            )

        feedback = [
            event["details"]["successful"]
            for event in self.load_history()
            if event["type"] == "feedback"
        ]

        if len(feedback) < window * 2:

            return {
                "status": "Insufficient feedback",
                "reviews_available":
                    len(feedback),
                "reviews_required":
                    window * 2
            }

        previous = feedback[
            -window * 2:-window
        ]

        recent = feedback[-window:]

        previous_rate = (
            sum(previous) / window * 100
        )

        recent_rate = (
            sum(recent) / window * 100
        )

        difference = (
            recent_rate - previous_rate
        )

        if difference > 0:
            trend = "Improving"

        elif difference < 0:
            trend = "Declining"

        else:
            trend = "Stable"

        return {
            "status": trend,
            "previous_success_rate":
                round(previous_rate, 2),
            "recent_success_rate":
                round(recent_rate, 2),
            "change_percentage_points":
                round(difference, 2)
        }

    # MODULE 8: ADAPTIVE RESEARCH STRATEGY

    def adapt_strategy(self):

        performance = (
            self.evaluate_performance()
        )

        priorities = (
            self.prioritize_research()
        )

        strategy = {
            "mode": "Balanced research",
            "recommended_topic":
                priorities[0]["topic"]
                if priorities else None,
            "recommendation":
                "Collect and compare evidence"
        }

        rate = performance[
            "review_success_rate"
        ]

        if performance["total_feedback"] < 5:

            strategy["mode"] = (
                "Initial learning"
            )

            strategy["recommendation"] = (
                "Gather evidence and request "
                "human review"
            )

        elif rate < 60:

            strategy["mode"] = (
                "Error correction"
            )

            strategy["recommendation"] = (
                "Review uncertain conclusions "
                "before expanding knowledge"
            )

        elif rate >= 85:

            strategy["mode"] = (
                "Knowledge expansion"
            )

            strategy["recommendation"] = (
                "Investigate new research "
                "questions while maintaining "
                "evidence standards"
            )

        return strategy

    # MODULE 9: COMPLETE LEARNING CYCLE

    def learn(self, topic=None):

        priorities = (
            self.prioritize_research()
        )

        if topic is None:

            topic = (
                priorities[0]["topic"]
                if priorities
                else "General"
            )

        reasoning_report = (
            self.reasoning.think(topic)
        )

        gaps = self.identify_knowledge_gaps()

        strategy = self.adapt_strategy()

        summary = {
            "topic": topic,
            "observations":
                reasoning_report["observations"],
            "conclusions": len(
                reasoning_report["conclusions"]
            ),
            "contradictions": len(
                reasoning_report["contradictions"]
            ),
            "hypotheses": len(
                reasoning_report["hypotheses"]
            ),
            "knowledge_gaps": len(gaps),
            "strategy": strategy
        }

        self.record_event(
            "learning_cycle",
            summary
        )

        return {
            "system": "AEGIS AI",
            "module": "Adaptive Learning",
            "timestamp": self.timestamp(),
            "summary": summary,
            "reasoning": reasoning_report,
            "research_priorities": priorities,
            "knowledge_gaps": gaps,
            "performance":
                self.evaluate_performance(),
            "learning_trend":
                self.learning_trend(),
            "limitations": [
                "Feedback must be reviewed.",
                "Confidence is not proof.",
                "Hypotheses require verification.",
                "Safety controls remain unchanged."
            ]
        }
