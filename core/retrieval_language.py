from core.ethics import EthicsEngine
from core.knowledge_retrieval import KnowledgeRetrieval


PROTECTED_INTENTS = {
    "greeting",
    "identity",
    "mission",
    "system_status",
    "farewell",
    "research_request"
}


class RetrievalLanguage:

    def __init__(self, retrieval=None, ethics=None):

        self.ethics = ethics or EthicsEngine()

        self.retrieval = (
            retrieval if retrieval is not None
            else KnowledgeRetrieval(
                ethics=self.ethics
            )
        )

    def enhance(self, message, original):

        if not isinstance(original, dict):
            return original

        if original.get("status") != "RESPONDED":
            return original

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if original.get("intent") in PROTECTED_INTENTS:
            return original

        if original.get("intent") == "follow_up":
            return original

        if self.ethics.detect_private_information(message):
            return {"status": "PRIVATE_INFORMATION"}

        report = self.retrieval.retrieve(
            message, limit=5
        )

        if report.get("status") != "RETRIEVED":
            return {
                "status": report.get("status", "BLOCKED")
            }

        result = dict(original)

        result["unified_retrieval"] = report

        result["scientific_evidence"] = report[
            "scientific_evidence"
        ]

        result["scientific_library_used"] = bool(
            report["scientific_evidence"]
        )

        evidence = report["scientific_evidence"]

        if evidence:

            primary = evidence[0]

            sections = [
                "Reviewed scientific knowledge:",
                "",
                primary["title"],
                primary["content"],
                "",
                "Reference: " + primary["source"]
            ]

            if len(evidence) > 1:

                sections.append("")
                sections.append(
                    "Additional potentially relevant references:"
                )

                for item in evidence[1:3]:

                    sections.append(
                        "- " + item["title"]
                        + ": " + item["source"]
                    )

            sections.extend([
                "",
                "Review status: operator reviewed.",
                "Independent verification: not performed."
            ])

            reasoning = original.get("reasoning")

            if isinstance(reasoning, dict):

                conflicts = reasoning.get(
                    "contradictions", []
                )

                if conflicts:

                    sections.append(
                        "Warning: existing symbolic knowledge "
                        "contains contradictions requiring review."
                    )

            result["original_language_response"] = (
                original.get("response", "")
            )

            result["response"] = "\n".join(sections)

        elif report["stored_observations"] or report[
            "graph_relationships"
        ]:

            result["response"] = (
                str(original.get("response", ""))
                + "\n\nAdditional stored information was found, "
                "but it is not independently verified scientific "
                "evidence."
            )

        else:

            result["response"] = (
                str(original.get("response", ""))
                + "\n\nNo relevant reviewed scientific "
                "library entry was found."
            )

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        return result
