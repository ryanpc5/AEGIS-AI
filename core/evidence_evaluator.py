import math
from urllib.parse import urlsplit

from core.ethics import EthicsEngine
from core.knowledge_retrieval import KnowledgeRetrieval


class EvidenceEvaluator:

    VERSION = "1.0.0"

    WEIGHTS = {
        "relevance": 0.50,
        "review": 0.25,
        "reference": 0.15,
        "completeness": 0.10
    }

    MAX_EVIDENCE = 100
    MINIMUM_SCORE = 0.75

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

    def reference_domain(self, source):

        if not self.safe_text(source, 500):
            return None

        try:
            parsed = urlsplit(source)

            if parsed.scheme != "https":
                return None

            if not parsed.hostname:
                return None

            if parsed.username or parsed.password:
                return None

            if parsed.port not in (None, 443):
                return None

            return parsed.hostname.lower()

        except ValueError:
            return None

    def evaluate_item(self, query, item, category):

        if not isinstance(item, dict):
            return None

        if item.get("review_status") != "REVIEWED":
            return None

        if (
            item.get("negative")
            or item.get("disputed")
            or item.get("status") == "DISPUTED"
        ):
            return None

        title = item.get("title")
        content = item.get("content")
        source = item.get("source")

        if not self.safe_text(title, 150):
            return None

        if not self.safe_text(content):
            return None

        domain = self.reference_domain(source)

        if domain is None:
            return None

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

        direct_match = KnowledgeRetrieval.subject_match(
            query, title
        )

        if category == "direct_scientific":
            if not direct_match:
                return None

        elif relevance < 0.5:
            return None

        components = {
            "relevance": relevance,
            "review": 1.0,
            "reference": 1.0,
            "completeness": min(
                1.0, len(content.strip()) / 150
            )
        }

        score = sum(
            components[name] * weight
            for name, weight in self.WEIGHTS.items()
        )

        score = round(score, 4)

        eligible = (
            category == "direct_scientific"
            and direct_match
            and score >= self.MINIMUM_SCORE
        )

        return {
            "id": item.get("id"),
            "title": title,
            "content": content,
            "source": source,
            "source_domain": domain,
            "classification": category,
            "evaluation_score": score,
            "score_components": components,
            "review_status": "REVIEWED",
            "eligible_as_primary": eligible,
            "independently_verified": False,
            "reference_verified_online": False,
            "truth_probability": None
        }

    def evaluate(self, classification_report):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if not isinstance(classification_report, dict):
            return {"status": "INVALID_REPORT"}

        if classification_report.get("status") != "CLASSIFIED":
            return {"status": "INVALID_REPORT"}

        query = classification_report.get("query")

        if not self.safe_text(query, 500):
            return {"status": "INVALID_QUERY"}

        authorization = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "evidence_evaluation"}
        )

        if not authorization.get("allowed"):
            return {"status": "BLOCKED"}

        groups = classification_report.get("evidence")

        if not isinstance(groups, dict):
            return {"status": "INVALID_REPORT"}

        primary = []
        supporting = []
        withheld = 0

        for category in (
            "direct_scientific",
            "supporting_scientific"
        ):

            entries = groups.get(category, [])

            if not isinstance(entries, list):
                return {"status": "INVALID_REPORT"}

            for item in entries[:self.MAX_EVIDENCE]:

                if self.ethics.is_shutdown():
                    return {"status": "STOPPED"}

                evaluated = self.evaluate_item(
                    query, item, category
                )

                if evaluated is None:
                    withheld += 1
                    continue

                if evaluated["eligible_as_primary"]:
                    primary.append(evaluated)

                elif category == "supporting_scientific":
                    supporting.append(evaluated)

                else:
                    withheld += 1

        primary.sort(
            key=lambda item: item["evaluation_score"],
            reverse=True
        )

        supporting.sort(
            key=lambda item: item["evaluation_score"],
            reverse=True
        )

        # Remove exact duplicate evidence.
        unique_primary = []
        seen = set()

        for item in primary:

            key = (
                item["title"].casefold(),
                item["content"].strip(),
                item["source"]
            )

            if key not in seen:
                seen.add(key)
                unique_primary.append(item)

        primary = unique_primary

        domains = sorted({
            item["source_domain"]
            for item in primary + supporting
        })

        excluded = groups.get("excluded", [])

        if not isinstance(excluded, list):
            return {"status": "INVALID_REPORT"}

        conflict_indicated = any(
            isinstance(item, dict)
            and "disputed" in str(
                item.get("reason", "")
            ).lower()
            for item in excluded[:400]
        )

        if conflict_indicated:
            readiness = "CONFLICT_REVIEW_REQUIRED"

        elif primary:
            readiness = "PRIMARY_EVIDENCE_AVAILABLE"

        else:
            readiness = "INSUFFICIENT_EVIDENCE"

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return {
            "system": "AEGIS AI",
            "module": "Evidence Evaluation",
            "version": self.VERSION,
            "status": "EVALUATED",
            "query": query,
            "readiness": readiness,
            "primary_evidence": primary,
            "supporting_evidence": supporting,
            "primary_count": len(primary),
            "supporting_count": len(supporting),
            "withheld_count": withheld,
            "reference_domains": domains,
            "reference_domain_count": len(domains),
            "conflict_indicated": conflict_indicated,
            "contradiction_analysis_complete": False,
            "answer_construction_eligible": (
                bool(primary)
                and not conflict_indicated
            ),
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "limitations": [
                "Evaluation scores do not measure truth.",
                "References have not been verified online.",
                "Operator review is not independent verification.",
                "Different domains do not establish independent sources.",
                "Semantic contradictions may remain undetected.",
                "Supporting evidence cannot replace primary evidence."
            ]
        }
