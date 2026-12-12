import sqlite3
import math

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

from config import DATA_DIR
from core.ethics import EthicsEngine
from core.tokenizer import Tokenizer

DATABASE = DATA_DIR / "conversation.db"

MEMORY_TYPES = (
    "episodic",
    "semantic",
    "preference"
)

MAX_MEMORIES = 10000
MAX_MEMORY_LENGTH = 1000


class ConversationMemory:

    def __init__(self, database=None):

        self.database = Path(
            database or DATABASE
        )

        self.database.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.ethics = EthicsEngine()
        self.tokenizer = Tokenizer()

        self.initialize()

    @contextmanager
    def connection(self):

        db = sqlite3.connect(
            self.database,
            timeout=10
        )

        db.row_factory = sqlite3.Row

        try:

            db.execute("PRAGMA secure_delete=ON")

            with db:
                yield db

        finally:

            db.close()

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def initialize(self):

        with self.connection() as db:

            db.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    content TEXT NOT NULL,
                    importance REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(category, topic, content)
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS
                memory_category_index
                ON memories(category)
            """)

    def validate(
        self,
        category,
        topic,
        content,
        importance
    ):

        if category not in MEMORY_TYPES:
            raise ValueError("Invalid memory category")

        if (
            not isinstance(topic, str)
            or not 1 <= len(topic.strip()) <= 100
        ):
            raise ValueError("Invalid topic")

        if (
            not isinstance(content, str)
            or not 1 <= len(content.strip())
            <= MAX_MEMORY_LENGTH
        ):
            raise ValueError("Invalid memory content")

        if type(importance) not in (int, float):
            raise ValueError("Invalid importance")

        if (
            not math.isfinite(importance)
            or not 0 <= importance <= 1
        ):
            raise ValueError(
                "Importance must be between 0 and 1"
            )

        if self.ethics.detect_private_information(
            topic + " " + content
        ):
            raise ValueError(
                "Possible private information detected"
            )

    def remember(
        self,
        category,
        topic,
        content,
        importance=0.5,
        operator_enabled=False
    ):

        if operator_enabled is not True:

            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        self.validate(
            category,
            topic,
            content,
            importance
        )

        topic = " ".join(
            topic.lower().split()
        )

        content = content.strip()

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            existing = db.execute("""
                SELECT id FROM memories
                WHERE category = ?
                AND topic = ?
                AND content = ?
            """, (
                category,
                topic,
                content
            )).fetchone()

            if existing:

                return {
                    "status": "DUPLICATE",
                    "id": existing["id"]
                }

            count = db.execute(
                "SELECT COUNT(*) FROM memories"
            ).fetchone()[0]

            if count >= MAX_MEMORIES:
                return {"status": "MEMORY_LIMIT"}

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            now = self.timestamp()

            cursor = db.execute("""
                INSERT INTO memories (
                    category,
                    topic,
                    content,
                    importance,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                category,
                topic,
                content,
                float(importance),
                now,
                now
            ))

            return {
                "status": "REMEMBERED",
                "id": cursor.lastrowid,
                "category": category,
                "topic": topic
            }

    def list_memories(
        self,
        category=None,
        limit=100
    ):

        limit = max(
            1,
            min(200, int(limit))
        )

        if (
            category is not None
            and category not in MEMORY_TYPES
        ):
            raise ValueError("Invalid category")

        with self.connection() as db:

            if category:

                rows = db.execute("""
                    SELECT * FROM memories
                    WHERE category = ?
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                """, (
                    category,
                    limit
                )).fetchall()

            else:

                rows = db.execute("""
                    SELECT * FROM memories
                    ORDER BY updated_at DESC, id DESC
                    LIMIT ?
                """, (
                    limit,
                )).fetchall()

        return [dict(row) for row in rows]

    def recall(self, query, limit=5):

        if self.ethics.is_shutdown():
            return []

        if not isinstance(query, str):
            raise ValueError("Invalid query")

        if not 1 <= len(query.strip()) <= 500:
            raise ValueError("Invalid query length")

        if self.ethics.detect_private_information(
            query
        ):
            return []

        keywords = set(
            self.tokenizer.keywords(query)
        )

        if not keywords:
            return []

        with self.connection() as db:

            rows = db.execute("""
                SELECT * FROM memories
                LIMIT ?
            """, (
                MAX_MEMORIES,
            )).fetchall()

        now = datetime.now(timezone.utc)

        results = []

        for row in rows:

            memory = dict(row)

            words = set(
                self.tokenizer.keywords(
                    memory["topic"]
                    + " "
                    + memory["content"]
                )
            )

            matches = keywords.intersection(words)

            if not matches:
                continue

            relevance = (
                len(matches) / len(keywords)
            )

            updated = datetime.fromisoformat(
                memory["updated_at"]
            )

            age_days = max(
                0,
                (now - updated).total_seconds()
                / 86400
            )

            recency = 1 / (
                1 + age_days / 30
            )

            score = (
                0.65 * relevance
                + 0.25 * memory["importance"]
                + 0.10 * recency
            )

            memory.update({
                "relevance": round(relevance, 4),
                "recency": round(recency, 4),
                "score": round(score, 4),
                "matched_words": sorted(matches)
            })

            results.append(memory)

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        if self.ethics.is_shutdown():
            return []

        return results[
            :max(1, min(20, int(limit)))
        ]

    def correct(
        self,
        memory_id,
        content,
        operator_enabled=False
    ):

        if operator_enabled is not True:

            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            row = db.execute("""
                SELECT * FROM memories
                WHERE id = ?
            """, (
                memory_id,
            )).fetchone()

            if not row:
                return {"status": "NOT_FOUND"}

            self.validate(
                row["category"],
                row["topic"],
                content,
                row["importance"]
            )

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            try:

                db.execute("""
                    UPDATE memories
                    SET content = ?,
                        updated_at = ?
                    WHERE id = ?
                """, (
                    content.strip(),
                    self.timestamp(),
                    memory_id
                ))

            except sqlite3.IntegrityError:

                return {"status": "DUPLICATE"}

            return {
                "status": "CORRECTED",
                "id": memory_id
            }

    def forget(
        self,
        memory_id,
        operator_enabled=False
    ):

        if operator_enabled is not True:

            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        with self.connection() as db:

            cursor = db.execute("""
                DELETE FROM memories
                WHERE id = ?
            """, (
                memory_id,
            ))

            return {
                "status": (
                    "DELETED"
                    if cursor.rowcount
                    else "NOT_FOUND"
                )
            }

    def clear(
        self,
        confirmation,
        operator_enabled=False
    ):

        if (
            operator_enabled is not True
            or confirmation != "DELETE ALL MEMORIES"
        ):

            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        with self.connection() as db:

            cursor = db.execute(
                "DELETE FROM memories"
            )

            return {
                "status": "CLEARED",
                "deleted": cursor.rowcount
            }

    def status(self):

        with self.connection() as db:

            rows = db.execute("""
                SELECT category, COUNT(*) AS count
                FROM memories
                GROUP BY category
            """).fetchall()

        counts = {
            category: 0
            for category in MEMORY_TYPES
        }

        for row in rows:

            counts[row["category"]] = row["count"]

        return {
            "system": "AEGIS AI",
            "module": "Conversational memory",
            "total_memories": sum(counts.values()),
            "categories": counts,
            "maximum_memories": MAX_MEMORIES,
            "persistent_storage": True,
            "automatic_conversation_storage": False,
            "external_ai_used": False
        }
