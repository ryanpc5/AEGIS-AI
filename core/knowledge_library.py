import sqlite3
import re
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.parse import urlsplit

from config import DATA_DIR, RESEARCH_TOPICS
from core.ethics import EthicsEngine


DATABASE = DATA_DIR / "knowledge_library" / "library.db"

MAX_ENTRIES = 1000000

CATEGORIES = (
    "Physics",
    "Chemistry",
    "Biology",
    "Medicine",
    "Neuroscience",
    "Mathematics",
    "Astronomy",
    "Earth science",
    "Computer science",
    "Artificial intelligence",
    "Engineering",
    "Energy science",
    "Agriculture",
    "Environmental science",
    "Water science",
    "Education",
    "History",
    "Human society",
    "Philosophy",
    "Disaster prevention"
)

STOP_WORDS = {
    "what", "is", "are", "the", "a", "an",
    "how", "does", "do", "can", "we", "of",
    "to", "in", "explain", "tell", "me",
    "about", "why", "please", "work"
}


class KnowledgeLibrary:

    def __init__(self, database=None, ethics=None):

        self.database = Path(database or DATABASE)
        self.database.parent.mkdir(
            parents=True, exist_ok=True
        )

        self.ethics = ethics or EthicsEngine()
        self.initialize()

    @contextmanager
    def connection(self):

        db = sqlite3.connect(
            self.database, timeout=10
        )

        db.row_factory = sqlite3.Row

        try:
            with db:
                yield db
        finally:
            db.close()

    def initialize(self):

        with self.connection() as db:

            db.execute("""
                CREATE TABLE IF NOT EXISTS knowledge (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    category TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    content TEXT NOT NULL,
                    keywords TEXT NOT NULL,
                    source TEXT NOT NULL,
                    review_status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS
                knowledge_fts USING fts5(
                    title,
                    content,
                    keywords,
                    content='knowledge',
                    content_rowid='id',
                    tokenize='porter unicode61'
                )
            """)

            db.execute("""
                CREATE TRIGGER IF NOT EXISTS knowledge_insert
                AFTER INSERT ON knowledge BEGIN
                    INSERT INTO knowledge_fts(
                        rowid, title, content, keywords
                    )
                    VALUES (
                        new.id, new.title,
                        new.content, new.keywords
                    );
                END
            """)

    def add_entry(
        self,
        entry,
        operator_enabled=False
    ):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if operator_enabled is not True:
            return {"status": "APPROVAL_REQUIRED"}

        if not isinstance(entry, dict):
            return {"status": "INVALID_ENTRY"}

        fields = (
            "title", "category", "domain",
            "content", "keywords", "source"
        )

        if any(
            not isinstance(entry.get(key), str)
            or not entry[key].strip()
            for key in fields
        ):
            return {"status": "INVALID_ENTRY"}

        title, category, domain, content, keywords, source = (
            entry[key].strip() for key in fields
        )

        if category not in CATEGORIES:
            return {"status": "INVALID_CATEGORY"}

        if domain not in RESEARCH_TOPICS:
            return {"status": "INVALID_DOMAIN"}

        if not (
            1 <= len(title) <= 150
            and 20 <= len(content) <= 4000
            and len(keywords) <= 500
            and len(source) <= 500
        ):
            return {"status": "INVALID_LENGTH"}

        try:
            url = urlsplit(source)

            if (
                url.scheme != "https"
                or not url.hostname
                or url.username
                or url.password
            ):
                return {"status": "INVALID_SOURCE"}

        except ValueError:
            return {"status": "INVALID_SOURCE"}

        if self.ethics.detect_private_information(
            " ".join((title, content, keywords, source))
        ):
            return {"status": "PRIVATE_INFORMATION"}

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            count = db.execute(
                "SELECT COUNT(*) FROM knowledge"
            ).fetchone()[0]

            if count >= MAX_ENTRIES:
                return {"status": "LIBRARY_FULL"}

            try:

                cursor = db.execute("""
                    INSERT INTO knowledge (
                        title, category, domain,
                        content, keywords, source,
                        review_status, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    title, category, domain,
                    content, keywords, source,
                    "PENDING_REVIEW",
                    datetime.now(timezone.utc).isoformat()
                ))

            except sqlite3.IntegrityError:
                return {"status": "DUPLICATE"}

            entry_id = cursor.lastrowid

        return {
            "status": "STORED",
            "id": entry_id,
            "title": title,
            "review_status": "PENDING_REVIEW"
        }

    def search(self, query, limit=10, reviewed_only=True):

        if self.ethics.is_shutdown():
            return []

        if not isinstance(query, str):
            return []

        if not 1 <= len(query.strip()) <= 500:
            return []

        if self.ethics.detect_private_information(query):
            return []

        if type(limit) is not int or not 1 <= limit <= 100:
            return []

        tokens = re.findall(
            r"[a-z0-9]+", query.lower()
        )

        tokens = list(dict.fromkeys(
            word for word in tokens
            if word not in STOP_WORDS
        ))[:20]

        if not tokens:
            return []

        expression = " OR ".join(
            '"' + word + '"' for word in tokens
        )

        sql = """
            SELECT k.*,
                bm25(knowledge_fts, 8.0, 1.0, 4.0)
                AS search_rank
            FROM knowledge_fts
            JOIN knowledge k
            ON k.id = knowledge_fts.rowid
            WHERE knowledge_fts MATCH ?
        """

        if reviewed_only:
            sql += " AND k.review_status = 'REVIEWED'"

        sql += " ORDER BY search_rank LIMIT ?"

        with self.connection() as db:

            rows = db.execute(
                sql, (expression, limit)
            ).fetchall()

        if self.ethics.is_shutdown():
            return []

        return [dict(row) for row in rows]

    def review_entry(
        self,
        entry_id,
        approved,
        operator_enabled=False
    ):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if operator_enabled is not True:
            return {"status": "APPROVAL_REQUIRED"}

        if type(entry_id) is not int:
            return {"status": "INVALID_ID"}

        if type(approved) is not bool:
            return {"status": "INVALID_REVIEW"}

        status = "REVIEWED" if approved else "REJECTED"

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            cursor = db.execute("""
                UPDATE knowledge
                SET review_status = ?
                WHERE id = ?
                AND review_status = 'PENDING_REVIEW'
            """, (status, entry_id))

            if cursor.rowcount == 0:
                return {"status": "NOT_PENDING"}

        return {"status": status, "id": entry_id}

    def list_entries(self, limit=100):

        if self.ethics.is_shutdown():
            return []

        if type(limit) is not int or not 1 <= limit <= 1000:
            return []

        with self.connection() as db:

            rows = db.execute("""
                SELECT * FROM knowledge
                ORDER BY id
                LIMIT ?
            """, (limit,)).fetchall()

        return [dict(row) for row in rows]

    def status(self):

        with self.connection() as db:

            total = db.execute(
                "SELECT COUNT(*) FROM knowledge"
            ).fetchone()[0]

            categories = db.execute("""
                SELECT category, COUNT(*) AS count
                FROM knowledge
                GROUP BY category
            """).fetchall()

            reviews = db.execute("""
                SELECT review_status, COUNT(*) AS count
                FROM knowledge
                GROUP BY review_status
            """).fetchall()

        return {
            "system": "AEGIS AI",
            "module": "Scientific Knowledge Library",
            "total_entries": total,
            "maximum_entries": MAX_ENTRIES,
            "categories": {
                row["category"]: row["count"]
                for row in categories
            },
            "review_status": {
                row["review_status"]: row["count"]
                for row in reviews
            },
            "full_text_search": True,
            "persistent_storage": True,
            "external_ai_used": False,
            "shutdown_active": self.ethics.is_shutdown()
        }
