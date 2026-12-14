import math

from core.ethics import EthicsEngine
from core.knowledge_retrieval import KnowledgeRetrieval


class EvidenceClassifier:

    VERSION = "1.0.0"

    CATEGORIES = (
        "direct_scientific",
        "supporting_scientific",
        "stored_observations",
        "graph_relationships",
        "personal_context",
        "excluded"
    )

    MAX_ITEMS_PER_GROUP = 100

    def __init__(self, ethics=None):
        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

    @staticmethod
    def normalize_score(value):
        try:
            if isinstance(value, bool):
                return 0.0

            score = float(value)

            if not math.isfinite(score):
                return 0.0

            return max(0.0, min(1.0, score))

        except (TypeError, ValueError, OverflowError):
            return 0.0

    def safe_text(self, value, maximum=4000):
        return (
            isinstance(value, str)
            and 0 < len(value.strip()) <= maximum
            and not self.ethics.detect_private_information(
                value
            )
        )

    def empty_groups(self):
        return {
            category: []
            for category in self.CATEGORIES
        }

    @staticmethod
    def exclude(groups, origin, reason):
        groups["excluded"].append({
            "origin": origin,
            "reason": reason
        })

    def classify_scientific(
        self, query, item, groups
    ):
        if not isinstance(item, dict):
            self.exclude(
                groups, "scientific_library",
                "Invalid evidence structure"
            )
            return

        if item.get("review_status") != "REVIEWED":
            self.exclude(
                groups, "scientific_library",
                "Scientific entry is not reviewed"
            )
            return

        if (
            item.get("negative")
            or item.get("disputed")
            or item.get("status") == "DISPUTED"
        ):
            self.exclude(
                groups, "scientific_library",
                "Disputed or negative evidence"
            )
            return

        title = item.get("title")
        content = item.get("content")
        source = item.get("source")

        if not (
            self.safe_text(title, 150)
            and self.safe_text(content)
            and self.safe_text(source, 500)
        ):
            self.exclude(
                groups, "scientific_library",
                "Invalid or private evidence"
            )
            return

        if not source.startswith("https://"):
            self.exclude(
                groups, "scientific_library",
                "Invalid reference"
            )
            return

        query_words = KnowledgeRetrieval.keywords(
            query
        )

        evidence_words = KnowledgeRetrieval.keywords(
            title + " " + content
        )

        relevance = (
            len(query_words & evidence_words)
            / len(query_words)
            if query_words else 0.0
        )

        direct = KnowledgeRetrieval.subject_match(
            query, title
        )

        if direct:
            category = "direct_scientific"

        elif relevance >= 0.5:
            category = "supporting_scientific"

        else:
            self.exclude(
                groups, "scientific_library",
                "Insufficient subject relevance"
            )
            return

        groups[category].append({
            "id": item.get("id"),
            "title": title,
            "content": content,
            "source": source,
            "classification": category,
            "relevance": round(relevance, 4),
            "review_status": "REVIEWED",
            "independently_verified": False,
            "eligible_as_primary": direct,
            "requires_further_evaluation": True
        })

    def classify_secondary(
        self, query, item, category, groups
    ):
        if not isinstance(item, dict):
            self.exclude(
                groups, category,
                "Invalid evidence structure"
            )
            return

        if (
            item.get("negative")
            or item.get("disputed")
            or item.get("status") == "DISPUTED"
        ):
            self.exclude(
                groups, category,
                "Disputed or negative evidence"
            )
            return

        content = item.get("content")

        if not self.safe_text(content):
            self.exclude(
                groups, category,
                "Invalid or private content"
            )
            return

        query_words = KnowledgeRetrieval.keywords(
            query
        )

        content_words = KnowledgeRetrieval.keywords(
            content
        )

        relevance = (
            len(query_words & content_words)
            / len(query_words)
            if query_words else 0.0
        )

        minimum = (
            0.25 if category == "personal_context"
            else 0.5
        )

        if relevance < minimum:
            self.exclude(
                groups, category,
                "Insufficient relevance"
            )
            return

        source = item.get("source", "")

        if source and not self.safe_text(source, 500):
            self.exclude(
                groups, category,
                "Invalid or private source"
            )
            return

        groups[category].append({
            "id": item.get("id"),
            "content": content,
            "source": source,
            "classification": category,
            "confidence": self.normalize_score(
                item.get("confidence", 0.0)
            ),
            "relevance": round(relevance, 4),
            "independently_verified": False,
            "eligible_as_primary": False,
            "requires_further_evaluation": True
        })

    def classify(self, query, retrieval_report):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if not isinstance(query, str):
            return {"status": "INVALID_QUERY"}

        if not 1 <= len(query.strip()) <= 500:
            return {"status": "INVALID_QUERY"}

        if self.ethics.detect_private_information(query):
            return {"status": "PRIVATE_INFORMATION"}

        if not isinstance(retrieval_report, dict):
            return {"status": "INVALID_REPORT"}

        if retrieval_report.get("status") != "RETRIEVED":
            return {"status": "INVALID_REPORT"}

        if retrieval_report.get("query") != query:
            return {"status": "QUERY_MISMATCH"}

        authorization = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "evidence_classification"}
        )

        if not authorization.get("allowed"):
            return {"status": "BLOCKED"}

        groups = self.empty_groups()

        mappings = (
            ("scientific_evidence", "scientific"),
            ("stored_observations", "stored_observations"),
            ("graph_relationships", "graph_relationships"),
            ("personal_context", "personal_context")
        )

        for input_name, category in mappings:

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            entries = retrieval_report.get(
                input_name, []
            )

            if not isinstance(entries, list):
                self.exclude(
                    groups, category,
                    "Invalid evidence collection"
                )
                continue

            for item in entries[
                :self.MAX_ITEMS_PER_GROUP
            ]:
                if self.ethics.is_shutdown():
                    return {"status": "STOPPED"}

                if category == "scientific":
                    self.classify_scientific(
                        query, item, groups
                    )
                else:
                    self.classify_secondary(
                        query, item, category, groups
                    )

        for category in self.CATEGORIES:
            if category != "excluded":
                groups[category].sort(
                    key=lambda item: item["relevance"],
                    reverse=True
                )

        counts = {
            category: len(entries)
            for category, entries in groups.items()
        }

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return {
            "system": "AEGIS AI",
            "module": "Evidence Classification",
            "version": self.VERSION,
            "status": "CLASSIFIED",
            "query": query,
            "evidence": groups,
            "counts": counts,
            "primary_evidence_available": bool(
                groups["direct_scientific"]
            ),
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "limitations": [
                "Classification does not establish truth.",
                "Operator review is not independent verification.",
                "Supporting evidence cannot replace direct evidence.",
                "Personal context is not scientific evidence.",
                "Keyword relevance is not semantic understanding.",
                "Further contradiction evaluation is required."
            ]
        }
