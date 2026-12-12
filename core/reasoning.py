import json
import re
from datetime import datetime, timezone

from core.memory import Memory


class ReasoningEngine:

    def __init__(self):
        self.memory = Memory()

        self.max_cycles = 10
        self.max_facts = 1000

        self.rules = [
            {
                "name": "Classification",
                "first": "is_a",
                "second": "is_a",
                "result": "is_a",
                "weight": 0.95
            },
            {
                "name": "Property inheritance",
                "first": "is_a",
                "second": "has_property",
                "result": "has_property",
                "weight": 0.85
            }
        ]

    def normalize(self, value):
        return " ".join(
            str(value).lower().strip().split()
        )

    # MODULE 1: STRUCTURED KNOWLEDGE

    def add_fact(
        self,
        subject,
        relation,
        object_value,
        topic="General",
        source="user",
        confidence=0.5,
        negative=False
    ):
        fact = {
            "type": "fact",
            "subject": self.normalize(subject),
            "relation": self.normalize(relation),
            "object": self.normalize(object_value),
            "negative": bool(negative)
        }

        return self.memory.remember(
            topic=topic,
            information=json.dumps(
                fact, sort_keys=True
            ),
            source=source,
            confidence=confidence
        )

    def load_facts(self):
        facts = []

        for entry in self.memory.load():
            try:
                fact = json.loads(
                    entry["information"]
                )

                if not isinstance(fact, dict):
                    continue

                if fact.get("type") != "fact":
                    continue

                if not all(
                    isinstance(fact.get(key), str)
                    for key in [
                        "subject",
                        "relation",
                        "object"
                    ]
                ):
                    continue

                fact["confidence"] = entry.get(
                    "confidence", 0.5
                )

                fact["source"] = entry.get(
                    "source", "unknown"
                )

                fact["evidence"] = [entry["id"]]
                fact["derived"] = False
                fact["topic"] = entry["topic"]

                facts.append(fact)

            except (
                ValueError,
                TypeError,
                KeyError
            ):
                continue

        return facts

    def fact_key(self, fact):
        return (
            fact["subject"],
            fact["relation"],
            fact["object"],
            fact.get("negative", False)
        )

    # MODULE 2: LOGICAL INFERENCE

    def infer(self, facts):
        known = {}

        for fact in facts:
            key = self.fact_key(fact)

            if (
                key not in known
                or fact["confidence"]
                > known[key]["confidence"]
            ):
                known[key] = fact

        conclusions = []

        for cycle in range(self.max_cycles):
            new_facts = {}
            current = list(known.values())

            for first in current:

                if first.get("negative"):
                    continue

                for second in current:

                    if second.get("negative"):
                        continue

                    if (
                        first["object"]
                        != second["subject"]
                    ):
                        continue

                    for rule in self.rules:

                        if (
                            first["relation"]
                            != rule["first"]
                            or second["relation"]
                            != rule["second"]
                        ):
                            continue

                        if (
                            first["subject"]
                            == second["object"]
                        ):
                            continue

                        confidence = round(
                            min(
                                first["confidence"],
                                second["confidence"]
                            ) * rule["weight"],
                            4
                        )

                        result = {
                            "type": "fact",
                            "subject": first["subject"],
                            "relation": rule["result"],
                            "object": second["object"],
                            "negative": False,
                            "confidence": confidence,
                            "derived": True,
                            "source": "AEGIS inference",
                            "rule": rule["name"],
                            "evidence": sorted(set(
                                first["evidence"]
                                + second["evidence"]
                            ))
                        }

                        key = self.fact_key(result)

                        if key in known:
                            continue

                        previous = new_facts.get(key)

                        if (
                            previous is None
                            or confidence
                            > previous["confidence"]
                        ):
                            new_facts[key] = result

                        if (
                            len(known) + len(new_facts)
                            >= self.max_facts
                        ):
                            return conclusions + list(
                                new_facts.values()
                            )

            if not new_facts:
                break

            known.update(new_facts)

            conclusions.extend(
                new_facts.values()
            )

        return conclusions

    # MODULE 3: CONTRADICTION DETECTION

    def detect_contradictions(self, facts):
        groups = {}

        for fact in facts:
            key = (
                fact["subject"],
                fact["relation"],
                fact["object"]
            )

            groups.setdefault(
                key,
                {"positive": [], "negative": []}
            )

            side = (
                "negative"
                if fact.get("negative")
                else "positive"
            )

            groups[key][side].append(fact)

        conflicts = []

        for key, group in groups.items():

            if (
                group["positive"]
                and group["negative"]
            ):
                conflicts.append({
                    "claim": " ".join(key),
                    "supporting": group["positive"],
                    "opposing": group["negative"],
                    "status": "unresolved",
                    "recommendation":
                        "Investigate both claims "
                        "before accepting either."
                })

        return conflicts

    # MODULE 4: EVIDENCE EVALUATION

    def evaluate_evidence(self, facts):
        groups = {}

        for fact in facts:
            key = self.fact_key(fact)
            groups.setdefault(key, []).append(fact)

        evaluations = []

        for key, entries in groups.items():

            sources = sorted(set(
                entry["source"]
                for entry in entries
            ))

            confidence = max(
                entry["confidence"]
                for entry in entries
            )

            opposite = (
                key[0],
                key[1],
                key[2],
                not key[3]
            )

            disputed = opposite in groups

            if disputed:
                status = "Disputed"

            elif confidence >= 0.8:
                status = "High assigned confidence"

            elif confidence >= 0.5:
                status = "Moderate assigned confidence"

            else:
                status = "Low assigned confidence"

            evaluations.append({
                "subject": key[0],
                "relation": key[1],
                "object": key[2],
                "negative": key[3],
                "confidence": confidence,
                "sources": sources,
                "source_count": len(sources),
                "status": status,
                "verified": False
            })

        return evaluations

    # MODULE 5: HYPOTHESIS GENERATION

    def generate_hypotheses(self, facts):
        hypotheses = []
        existing = set(
            self.fact_key(fact)
            for fact in facts
        )

        generated = set()

        for first in facts:

            if first.get("negative"):
                continue

            if first["relation"] != "associated_with":
                continue

            for second in facts:

                if second.get("negative"):
                    continue

                if (
                    second["relation"]
                    != "associated_with"
                ):
                    continue

                if (
                    first["object"]
                    != second["subject"]
                ):
                    continue

                if (
                    first["subject"]
                    == second["object"]
                ):
                    continue

                key = (
                    first["subject"],
                    "associated_with",
                    second["object"],
                    False
                )

                opposite = (
                    key[0], key[1], key[2], True
                )

                if (
                    key in existing
                    or opposite in existing
                    or key in generated
                ):
                    continue

                generated.add(key)

                hypotheses.append({
                    "type": "hypothesis",
                    "subject": first["subject"],
                    "relation": "associated_with",
                    "object": second["object"],
                    "statement": (
                        f"{first['subject']} may be "
                        f"associated with "
                        f"{second['object']}."
                    ),
                    "priority_score": round(
                        min(
                            first["confidence"],
                            second["confidence"]
                        ) * 0.3,
                        4
                    ),
                    "evidence": sorted(set(
                        first["evidence"]
                        + second["evidence"]
                    )),
                    "status": "Untested",
                    "verification_required": True,
                    "test": (
                        "Search for direct evidence, "
                        "alternative explanations "
                        "and confounding variables."
                    )
                })

                if len(hypotheses) >= 20:
                    return hypotheses

        return hypotheses

    # MODULE 6: KNOWLEDGE CONNECTIONS

    def find_connections(self, facts):
        connections = {}

        for fact in facts:

            if fact.get("negative"):
                continue

            subject = fact["subject"]
            object_value = fact["object"]

            connections.setdefault(
                subject, set()
            ).add(object_value)

            connections.setdefault(
                object_value, set()
            ).add(subject)

        return [
            {
                "concept": concept,
                "connections": sorted(values),
                "connection_count": len(values)
            }
            for concept, values
            in sorted(connections.items())
        ]

    # MODULE 7: RESEARCH QUESTIONS

    def research_questions(
        self,
        topic,
        observations,
        conflicts,
        hypotheses
    ):
        questions = []

        if not observations:
            questions.append(
                f"What reliable evidence is "
                f"available about {topic}?"
            )

        for conflict in conflicts:
            questions.append(
                "What evidence could resolve "
                f"the disputed claim: "
                f"{conflict['claim']}?"
            )

        for hypothesis in hypotheses:
            questions.append(
                f"Is there direct evidence "
                f"connecting "
                f"{hypothesis['subject']} and "
                f"{hypothesis['object']}?"
            )

        questions.append(
            f"What important information about "
            f"{topic} is currently missing?"
        )

        return list(dict.fromkeys(questions))[:20]

    # MODULE 8: COMPLETE REASONING CYCLE

    def analyze(self, topic="General"):
        observations = self.memory.recall(topic)

        facts = self.load_facts()[:500]

        initial_conflicts = (
            self.detect_contradictions(facts)
        )

        disputed_keys = {
            (
                conflict["supporting"][0]["subject"],
                conflict["supporting"][0]["relation"],
                conflict["supporting"][0]["object"]
            )
            for conflict in initial_conflicts
        }

        usable = [
            fact for fact in facts
            if (
                fact["subject"],
                fact["relation"],
                fact["object"]
            ) not in disputed_keys
        ]

        conclusions = self.infer(usable)

        all_facts = facts + conclusions

        conflicts = self.detect_contradictions(
            all_facts
        )

        # Exclude conclusions that depend on
        # evidence involved in detected conflicts.

        disputed_evidence = set()

        for conflict in conflicts:
            for entry in (
                conflict["supporting"]
                + conflict["opposing"]
            ):
                disputed_evidence.update(
                    entry["evidence"]
                )

        accepted = [
            fact for fact in conclusions
            if not disputed_evidence.intersection(
                fact["evidence"]
            )
        ]

        clean_facts = [
            fact for fact in facts + accepted
            if not disputed_evidence.intersection(
                fact["evidence"]
            )
        ]

        hypotheses = self.generate_hypotheses(
            clean_facts
        )

        report = {
            "system": "AEGIS AI",
            "module": "Independent Reasoning",
            "topic": topic,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "observations": len(observations),
            "facts_analyzed": len(facts),
            "conclusions": accepted,
            "withheld_conclusions": (
                len(conclusions) - len(accepted)
            ),
            "contradictions": conflicts,
            "evidence_evaluation":
                self.evaluate_evidence(all_facts),
            "hypotheses": hypotheses,
            "knowledge_connections":
                self.find_connections(clean_facts),
            "research_questions":
                self.research_questions(
                    topic,
                    observations,
                    conflicts,
                    hypotheses
                ),
            "limitations": [
                "Confidence scores are heuristic.",
                "Sources are not independently verified.",
                "Inference depends on supplied facts.",
                "Hypotheses are not established facts."
            ]
        }

        return report

    def think(self, topic="General"):
        return self.analyze(topic)
