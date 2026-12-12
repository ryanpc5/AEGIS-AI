import sqlite3
import math
import re

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from collections import deque

from config import DATA_DIR
from core.ethics import EthicsEngine

DATABASE = DATA_DIR / "knowledge_graph.db"

RELATIONS = (
    "is_a",
    "has_property",
    "part_of",
    "related_to",
    "causes",
    "produces",
    "requires",
    "supports",
    "prevents",
    "uses"
)

MAX_RELATIONSHIPS = 10000
MAX_INFERENCES = 500

RULES = {
    ("is_a", "is_a"): ("is_a", 0.95),
    ("is_a", "has_property"): ("has_property", 0.85)
}


class KnowledgeGraph:

    def __init__(self, database=None):

        self.database = Path(database or DATABASE)

        self.database.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.ethics = EthicsEngine()

        self.initialize()

    @contextmanager
    def connection(self):

        db = sqlite3.connect(
            self.database,
            timeout=10
        )

        db.row_factory = sqlite3.Row

        try:

            with db:
                yield db

        finally:

            db.close()

    @staticmethod
    def timestamp():

        return datetime.now(
            timezone.utc
        ).isoformat()

    @staticmethod
    def normalize(value):

        if not isinstance(value, str):
            raise ValueError("Concept must be text")

        value = " ".join(
            value.lower().strip().split()
        )

        if not 1 <= len(value) <= 100:
            raise ValueError("Invalid concept length")

        return value

    def initialize(self):

        with self.connection() as db:

            db.execute("PRAGMA secure_delete=ON")

            db.execute("""
                CREATE TABLE IF NOT EXISTS relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    object TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    negative INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(
                        subject,
                        relation,
                        object,
                        source,
                        negative
                    )
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS
                subject_index
                ON relationships(subject)
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS
                object_index
                ON relationships(object)
            """)

    def add_relationship(
        self,
        subject,
        relation,
        object_value,
        source="operator reviewed",
        confidence=0.5,
        negative=False,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {"status": "AUTHORIZATION_REQUIRED"}

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        subject = self.normalize(subject)
        object_value = self.normalize(object_value)

        if relation not in RELATIONS:
            raise ValueError("Unsupported relationship")

        if subject == object_value:
            raise ValueError("Self relationships are excluded")

        if type(negative) is not bool:
            raise ValueError("Invalid claim polarity")

        if type(confidence) not in (int, float):
            raise ValueError("Invalid confidence")

        if not math.isfinite(confidence):
            raise ValueError("Invalid confidence")

        if not 0 <= confidence <= 1:
            raise ValueError("Confidence must be 0 to 1")

        if not isinstance(source, str):
            raise ValueError("Invalid source")

        source = source.strip()

        if not 1 <= len(source) <= 300:
            raise ValueError("Invalid source length")

        if self.ethics.detect_private_information(
            subject + " " + object_value + " " + source
        ):
            raise ValueError(
                "Possible private information detected"
            )

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            existing = db.execute("""
                SELECT id FROM relationships
                WHERE subject = ?
                AND relation = ?
                AND object = ?
                AND source = ?
                AND negative = ?
            """, (
                subject,
                relation,
                object_value,
                source,
                int(negative)
            )).fetchone()

            if existing:
                return {
                    "status": "DUPLICATE",
                    "id": existing["id"]
                }

            count = db.execute("""
                SELECT COUNT(*) FROM relationships
            """).fetchone()[0]

            if count >= MAX_RELATIONSHIPS:
                return {"status": "GRAPH_LIMIT"}

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            cursor = db.execute("""
                INSERT INTO relationships (
                    subject,
                    relation,
                    object,
                    source,
                    confidence,
                    negative,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                subject,
                relation,
                object_value,
                source,
                confidence,
                int(negative),
                self.timestamp()
            ))

            return {
                "status": "STORED",
                "id": cursor.lastrowid,
                "subject": subject,
                "relation": relation,
                "object": object_value
            }

    def relationships(self):

        with self.connection() as db:

            rows = db.execute("""
                SELECT * FROM relationships
                ORDER BY id
                LIMIT ?
            """, (
                MAX_RELATIONSHIPS,
            )).fetchall()

        return [dict(row) for row in rows]

    def concepts(self):

        nodes = set()

        for edge in self.relationships():

            nodes.add(edge["subject"])
            nodes.add(edge["object"])

        return sorted(nodes)

    @staticmethod
    def claim_key(edge):

        return (
            edge["subject"],
            edge["relation"],
            edge["object"]
        )

    def contradictions(self, edges=None):

        if edges is None:
            edges = self.relationships()

        claims = {}

        for edge in edges:

            key = self.claim_key(edge)

            group = claims.setdefault(
                key,
                {"positive": [], "negative": []}
            )

            side = (
                "negative"
                if edge["negative"]
                else "positive"
            )

            group[side].append(edge)

        conflicts = []

        for key, group in claims.items():

            if group["positive"] and group["negative"]:

                conflicts.append({
                    "subject": key[0],
                    "relation": key[1],
                    "object": key[2],
                    "supporting": group["positive"],
                    "opposing": group["negative"],
                    "status": "DISPUTED"
                })

        return conflicts

    def clean_edges(self, edges=None):

        if edges is None:
            edges = self.relationships()

        disputed = {
            self.claim_key(item)
            for item in self.contradictions(edges)
        }

        return [
            edge for edge in edges
            if not edge["negative"]
            and self.claim_key(edge) not in disputed
        ]

    def search(self, query, limit=50):

        if self.ethics.is_shutdown():
            return []

        query = self.normalize(query)

        if self.ethics.detect_private_information(query):
            return []

        words = set(
            re.findall(r"[a-z0-9]+", query)
        )

        matches = []

        for edge in self.relationships():

            text = (
                edge["subject"] + " "
                + edge["relation"] + " "
                + edge["object"]
            )

            tokens = set(
                re.findall(r"[a-z0-9]+", text)
            )

            overlap = words.intersection(tokens)

            if not overlap:
                continue

            result = dict(edge)

            result["relevance"] = round(
                len(overlap) / max(1, len(words)),
                4
            )

            matches.append(result)

        matches.sort(
            key=lambda item: (
                item["relevance"],
                item["confidence"]
            ),
            reverse=True
        )

        return matches[:max(1, min(100, int(limit)))]

    def neighbors(self, concept):

        if self.ethics.is_shutdown():
            return []

        concept = self.normalize(concept)

        return [
            edge for edge in self.clean_edges()
            if concept in (
                edge["subject"],
                edge["object"]
            )
        ][:100]

    def find_path(
        self,
        start,
        destination,
        max_depth=4
    ):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        start = self.normalize(start)
        destination = self.normalize(destination)

        max_depth = max(
            1,
            min(6, int(max_depth))
        )

        edges = self.clean_edges()

        adjacency = {}

        for edge in edges:

            adjacency.setdefault(
                edge["subject"], []
            ).append(edge)

        queue = deque([
            (start, [start], [])
        ])

        visited = {start}

        while queue:

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            node, path, evidence = queue.popleft()

            if node == destination:

                return {
                    "status": "FOUND",
                    "path": path,
                    "relationships": evidence,
                    "distance": len(evidence),
                    "logical_proof": False
                }

            if len(evidence) >= max_depth:
                continue

            for edge in adjacency.get(node, []):

                target = edge["object"]

                if target in visited:
                    continue

                visited.add(target)

                queue.append((
                    target,
                    path + [target],
                    evidence + [edge]
                ))

        return {
            "status": "NOT_FOUND",
            "path": []
        }

    def infer(self):

        if self.ethics.is_shutdown():
            return []

        original = self.relationships()

        facts = []

        for edge in self.clean_edges(original):

            item = dict(edge)

            item["evidence"] = [edge["id"]]
            item["depth"] = 0

            facts.append(item)

        known = {
            self.claim_key(edge)
            for edge in original
        }

        conclusions = []

        for cycle in range(3):

            if self.ethics.is_shutdown():
                return []

            adjacency = {}

            for fact in facts:

                adjacency.setdefault(
                    fact["subject"], []
                ).append(fact)

            new = []

            comparisons = 0

            for first in facts:

                for second in adjacency.get(
                    first["object"], []
                ):

                    comparisons += 1

                    if comparisons > 100000:
                        return conclusions

                    rule = RULES.get((
                        first["relation"],
                        second["relation"]
                    ))

                    if rule is None:
                        continue

                    relation, weight = rule

                    subject = first["subject"]
                    target = second["object"]

                    if subject == target:
                        continue

                    key = (
                        subject,
                        relation,
                        target
                    )

                    if key in known:
                        continue

                    confidence = min(
                        first["confidence"],
                        second["confidence"]
                    ) * weight

                    item = {
                        "subject": subject,
                        "relation": relation,
                        "object": target,
                        "negative": 0,
                        "confidence": round(
                            confidence, 4
                        ),
                        "evidence": sorted(set(
                            first["evidence"]
                            + second["evidence"]
                        )),
                        "depth": max(
                            first["depth"],
                            second["depth"]
                        ) + 1,
                        "status": "INFERRED",
                        "verified": False
                    }

                    known.add(key)

                    new.append(item)
                    conclusions.append(item)

                    if len(conclusions) >= MAX_INFERENCES:
                        return conclusions

            if not new:
                break

            facts.extend(new)

        if self.ethics.is_shutdown():
            return []

        return conclusions

    def discover_relationships(self):

        if self.ethics.is_shutdown():
            return []

        original = self.relationships()

        edges = [
            edge for edge in self.clean_edges(original)
            if edge["relation"] == "related_to"
        ]

        known = {
            self.claim_key(edge)
            for edge in original
        }

        adjacency = {}

        for edge in edges:

            adjacency.setdefault(
                edge["subject"], []
            ).append(edge)

        hypotheses = []

        comparisons = 0

        for first in edges:

            for second in adjacency.get(
                first["object"], []
            ):

                comparisons += 1

                if comparisons > 100000:
                    return hypotheses

                subject = first["subject"]
                target = second["object"]

                key = (
                    subject,
                    "related_to",
                    target
                )

                if subject == target or key in known:
                    continue

                hypotheses.append({
                    "subject": subject,
                    "relation": "related_to",
                    "object": target,
                    "intermediate": first["object"],
                    "priority": round(
                        min(
                            first["confidence"],
                            second["confidence"]
                        ) * 0.3,
                        4
                    ),
                    "evidence": [
                        first["id"],
                        second["id"]
                    ],
                    "status": "UNTESTED",
                    "verification_required": True
                })

                known.add(key)

                if len(hypotheses) >= 50:
                    return hypotheses

        return hypotheses

    def graph_data(self, query=None):

        if self.ethics.is_shutdown():
            return {
                "status": "STOPPED",
                "nodes": [],
                "edges": []
            }

        edges = (
            self.search(query, limit=100)
            if query
            else self.relationships()[-100:]
        )

        nodes = {}

        for edge in edges:

            for concept in (
                edge["subject"],
                edge["object"]
            ):

                nodes[concept] = (
                    nodes.get(concept, 0) + 1
                )

        return {
            "status": "READY",
            "nodes": [
                {
                    "id": concept,
                    "label": concept,
                    "connections": count
                }
                for concept, count in sorted(
                    nodes.items()
                )
            ],
            "edges": edges,
            "visualization_limit": 100
        }

    def delete_relationship(
        self,
        relationship_id,
        operator_enabled=False
    ):

        if operator_enabled is not True:
            return {"status": "AUTHORIZATION_REQUIRED"}

        if type(relationship_id) is not int:
            raise ValueError("Invalid relationship ID")

        with self.connection() as db:

            db.execute("PRAGMA secure_delete=ON")

            cursor = db.execute("""
                DELETE FROM relationships
                WHERE id = ?
            """, (
                relationship_id,
            ))

            return {
                "status": (
                    "DELETED"
                    if cursor.rowcount
                    else "NOT_FOUND"
                )
            }

    def status(self):

        edges = self.relationships()

        nodes = {
            concept
            for edge in edges
            for concept in (
                edge["subject"],
                edge["object"]
            )
        }

        return {
            "system": "AEGIS AI",
            "module": "Independent knowledge graph",
            "concepts": len(nodes),
            "relationships": len(edges),
            "contradictions": len(
                self.contradictions(edges)
            ),
            "relationship_types": list(RELATIONS),
            "maximum_relationships": MAX_RELATIONSHIPS,
            "shutdown_active": self.ethics.is_shutdown(),
            "persistent_storage": True,
            "external_ai_used": False
        }
