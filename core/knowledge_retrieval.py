import re
import json
import math

from core.ethics import EthicsEngine
from core.memory import Memory
from core.knowledge_graph import KnowledgeGraph
from core.conversation_memory import ConversationMemory
from core.knowledge_library import KnowledgeLibrary


STOP_WORDS = {
    "what", "is", "are", "the", "a", "an",
    "how", "does", "do", "can", "could",
    "would", "should", "we", "i", "you",
    "of", "to", "in", "on", "for", "and",
    "or", "explain", "tell", "me", "about",
    "why", "please", "work", "works",
    "it", "this", "that", "with", "more",
    "have", "has", "be", "was", "were"
}


class KnowledgeRetrieval:

    def __init__(
        self,
        library=None,
        memory=None,
        graph=None,
        conversation=None,
        ethics=None
    ):

        self.ethics = ethics or EthicsEngine()

        self.library = (
            library if library is not None
            else KnowledgeLibrary()
        )

        self.memory = (
            memory if memory is not None
            else Memory()
        )

        self.graph = (
            graph if graph is not None
            else KnowledgeGraph()
        )

        self.conversation = (
            conversation if conversation is not None
            else ConversationMemory()
        )

    @staticmethod
    def normalize_word(word):

        word = word.lower()

        if len(word) > 4 and word.endswith("ies"):
            return word[:-3] + "y"

        if (
            len(word) > 3
            and word.endswith("s")
            and not word.endswith(("ss", "us", "is"))
        ):
            return word[:-1]

        return word

    @classmethod
    def keywords(cls, text):

        words = re.findall(
            r"[a-z0-9]+", str(text).lower()
        )

        return {
            cls.normalize_word(word)
            for word in words
            if word not in STOP_WORDS
            and len(word) > 1
        }

    @classmethod
    def relevance(cls, query, content):

        query_words = cls.keywords(query)
        content_words = cls.keywords(content)

        if not query_words:
            return 0.0

        matches = query_words & content_words

        return round(
            len(matches) / len(query_words), 4
        )

    @staticmethod
    def safe_confidence(value):

        try:
            number = float(value)

            if not math.isfinite(number):
                return 0.0

            return max(0.0, min(1.0, number))

        except (TypeError, ValueError):
            return 0.0

    def safe_text(self, text):

        return (
            isinstance(text, str)
            and not self.ethics.detect_private_information(text)
        )

    @classmethod
    def subject_match(cls, query, title):
        query_words = cls.keywords(query)
        title_words = cls.keywords(title)

        if not query_words or not title_words:
            return False

        return query_words == title_words

    def search_library(self, query, limit):

        rows = self.library.search(
            query,
            limit=30,
            reviewed_only=True
        )

        results = []

        for row in rows:

            if row.get("review_status") != "REVIEWED":
                continue

            searchable = " ".join((
                row["title"],
                row["keywords"],
                row["content"]
            ))

            score = self.relevance(query, searchable)

            if score < 0.25:
                continue

            if not self.subject_match(
                query, row["title"]
            ):
                continue

            if not self.safe_text(
                row["content"] + " " + row["source"]
            ):
                continue

            results.append({
                "id": row["id"],
                "title": row["title"],
                "category": row["category"],
                "domain": row["domain"],
                "content": row["content"],
                "source": row["source"],
                "relevance": score,
                "review_status": "REVIEWED",
                "independently_verified": False,
                "knowledge_type": "scientific_library"
            })

        # Stable sorting retains FTS ranking for ties.
        results.sort(
            key=lambda item: item["relevance"],
            reverse=True
        )

        return results[:limit]

    def search_observations(self, query, limit):

        results = []

        for entry in self.memory.load()[:10000]:

            information = str(
                entry.get("information", "")
            )

            try:
                fact = json.loads(information)

                if (
                    isinstance(fact, dict)
                    and fact.get("type") == "fact"
                ):

                    information = " ".join((
                        str(fact.get("subject", "")),
                        str(fact.get("relation", "")),
                        str(fact.get("object", ""))
                    ))

                    if fact.get("negative"):
                        information = (
                            "Negated claim: " + information
                        )

            except (ValueError, TypeError):
                pass

            score = self.relevance(query, information)

            if score < 0.5:
                continue

            source = str(entry.get("source", "unknown"))

            if not self.safe_text(information + " " + source):
                continue

            results.append({
                "id": entry.get("id"),
                "topic": entry.get("topic"),
                "content": information[:1500],
                "source": source,
                "confidence": self.safe_confidence(
                    entry.get("confidence")
                ),
                "relevance": score,
                "knowledge_type": "stored_observation",
                "independently_verified": False
            })

        results.sort(
            key=lambda item: (
                item["relevance"],
                item["confidence"]
            ),
            reverse=True
        )

        return results[:limit]

    def search_graph(self, query, limit):

        disputed = {
            (
                item["subject"],
                item["relation"],
                item["object"]
            )
            for item in self.graph.contradictions()
        }

        rows = self.graph.search(
            query[:100], limit=30
        )

        results = []

        for row in rows:

            claim = (
                row["subject"],
                row["relation"],
                row["object"]
            )

            if row.get("negative") or claim in disputed:
                continue

            content = " ".join(claim)

            score = self.relevance(
                query,
                row["subject"] + " " + row["object"]
            )

            if score < 0.5:
                continue

            source = str(row.get("source", "unknown"))

            if not self.safe_text(content + " " + source):
                continue

            results.append({
                "id": row["id"],
                "content": content,
                "subject": row["subject"],
                "relation": row["relation"],
                "object": row["object"],
                "source": source,
                "confidence": self.safe_confidence(
                    row.get("confidence")
                ),
                "relevance": score,
                "knowledge_type": "graph_relationship",
                "independently_verified": False
            })

        results.sort(
            key=lambda item: (
                item["relevance"],
                item["confidence"]
            ),
            reverse=True
        )

        return results[:limit]

    def search_conversation(self, query, limit):

        rows = self.conversation.recall(
            query, limit=limit
        )

        results = []

        for row in rows:

            content = str(row.get("content", ""))

            if not self.safe_text(content):
                continue

            if self.relevance(query, content) < 0.25:
                continue

            results.append({
                "id": row.get("id"),
                "category": row.get("category"),
                "topic": row.get("topic"),
                "content": content,
                "knowledge_type": "personal_context",
                "scientific_evidence": False
            })

        return results[:limit]

    def retrieve(self, query, limit=5):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if (
            not isinstance(query, str)
            or not 1 <= len(query.strip()) <= 500
            or type(limit) is not int
            or not 1 <= limit <= 10
        ):
            return {"status": "INVALID_INPUT"}

        query = query.strip()

        if not self.safe_text(query):
            return {"status": "PRIVATE_INFORMATION"}

        permission = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "unified_retrieval"}
        )

        if not permission.get("allowed"):
            return {
                "status": permission.get(
                    "status", "BLOCKED"
                )
            }

        library = self.search_library(query, limit)

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        observations = self.search_observations(
            query, limit
        )

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        graph = self.search_graph(query, limit)

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        memories = self.search_conversation(
            query, limit
        )

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return {
            "system": "AEGIS AI",
            "module": "Unified Knowledge Retrieval",
            "status": "RETRIEVED",
            "query": query,
            "scientific_evidence": library,
            "stored_observations": observations,
            "graph_relationships": graph,
            "personal_context": memories,
            "counts": {
                "scientific": len(library),
                "observations": len(observations),
                "graph": len(graph),
                "memories": len(memories)
            },
            "reviewed_scientific_evidence_available": bool(
                library
            ),
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "limitations": [
                "Scientific answers require direct title-subject matching.",
                "Relevance scores measure word overlap.",
                "Operator review does not prove factual accuracy.",
                "Stored observations may contain errors.",
                "Personal memories are not scientific evidence.",
                "No external source verification is performed."
            ]
        }
