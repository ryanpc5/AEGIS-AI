from core.ethics import EthicsEngine
from core.evidence_evaluator import EvidenceEvaluator


class AnswerConstructor:

    VERSION = "1.0.0"

    MAX_PRIMARY_EVIDENCE = 5
    MAX_CLAIMS = 10

    def __init__(self, ethics=None):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.evaluator = EvidenceEvaluator(
            ethics=self.ethics
        )

    def base_report(self, query):

        return {
            "system": "AEGIS AI",
            "module": "Scientific Answer Construction",
            "version": self.VERSION,
            "query": query,
            "status": "CONSTRUCTED",
            "answer": "",
            "claims": [],
            "references": [],
            "claim_count": 0,
            "reference_count": 0,
            "scientific_answer_available": False,
            "independently_verified": False,
            "validation_complete": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True
        }

    def construct(self, evaluation_report):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if not isinstance(evaluation_report, dict):
            return {"status": "INVALID_REPORT"}

        if evaluation_report.get("status") != "EVALUATED":
            return {"status": "INVALID_REPORT"}

        query = evaluation_report.get("query")

        if not isinstance(query, str):
            return {"status": "INVALID_QUERY"}

        if not 1 <= len(query.strip()) <= 500:
            return {"status": "INVALID_QUERY"}

        if self.ethics.detect_private_information(query):
            return {"status": "PRIVATE_INFORMATION"}

        authorization = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "scientific_answer_construction"}
        )

        if not authorization.get("allowed"):
            return {"status": "BLOCKED"}

        result = self.base_report(query)

        readiness = evaluation_report.get("readiness")

        result["readiness"] = readiness

        if (
            evaluation_report.get("conflict_indicated")
            or readiness == "CONFLICT_REVIEW_REQUIRED"
        ):

            result["answer"] = (
                "Potentially conflicting evidence was "
                "identified. Further operator review is "
                "required before a scientific answer "
                "can be constructed."
            )

            result["uncertainty"] = "UNRESOLVED_CONFLICT"

            return self.finalize(result)

        if (
            readiness != "PRIMARY_EVIDENCE_AVAILABLE"
            or evaluation_report.get(
                "answer_construction_eligible"
            ) is not True
        ):

            return self.insufficient_evidence(result)

        primary = evaluation_report.get(
            "primary_evidence", []
        )

        if not isinstance(primary, list):
            return {"status": "INVALID_REPORT"}

        claims = []
        references = []
        reference_numbers = {}
        seen_content = set()

        for item in primary[
            :self.MAX_PRIMARY_EVIDENCE
        ]:

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            checked = self.evaluator.evaluate_item(
                query,
                item,
                "direct_scientific"
            )

            if not checked:
                continue

            if not checked["eligible_as_primary"]:
                continue

            content = checked["content"].strip()
            source = checked["source"]
            title = checked["title"]

            normalized = " ".join(
                content.casefold().split()
            )

            if normalized in seen_content:
                continue

            seen_content.add(normalized)

            if source not in reference_numbers:

                number = len(references) + 1

                reference_numbers[source] = number

                references.append({
                    "number": number,
                    "title": title,
                    "url": source,
                    "review_status": "REVIEWED",
                    "independently_verified": False
                })

            number = reference_numbers[source]

            claims.append({
                "claim_id": len(claims) + 1,
                "text": content,
                "evidence_id": checked["id"],
                "reference_numbers": [number],
                "evidence_type": "direct_scientific",
                "evaluation_score": checked[
                    "evaluation_score"
                ],
                "independently_verified": False
            })

            if len(claims) >= self.MAX_CLAIMS:
                break

        if not claims:
            return self.insufficient_evidence(result)

        sections = [
            "Scientific explanation:",
            ""
        ]

        for claim in claims:

            citations = " ".join(
                "[" + str(number) + "]"
                for number in claim[
                    "reference_numbers"
                ]
            )

            sections.append(
                claim["text"] + " " + citations
            )

            sections.append("")

        sections.append("References:")

        for reference in references:

            sections.append(
                "[" + str(reference["number"]) + "] "
                + reference["title"]
                + " - "
                + reference["url"]
            )

        sections.extend([
            "",
            "Evidence assessment:",
            "Reviewed evidence entries: "
            + str(len(claims)),
            "Distinct reference URLs: "
            + str(len(references)),
            "",
            "Limitations:",
            "The information was reviewed by an operator.",
            "Independent verification has not been performed.",
            "References have not been checked online.",
            "Undetected contradictions may remain."
        ])

        result["answer"] = "\n".join(sections)
        result["claims"] = claims
        result["references"] = references
        result["claim_count"] = len(claims)
        result["reference_count"] = len(references)

        result["scientific_answer_available"] = True

        result["uncertainty"] = (
            "OPERATOR_REVIEWED_NOT_INDEPENDENTLY_VERIFIED"
        )

        result["construction_method"] = (
            "EXTRACTIVE_EVIDENCE_ASSEMBLY"
        )

        return self.finalize(result)

    def insufficient_evidence(self, result):

        result["answer"] = (
            "I currently have insufficient relevant "
            "reviewed scientific evidence to construct "
            "a reliable answer. Further reviewed "
            "research is required."
        )

        result["uncertainty"] = "INSUFFICIENT_EVIDENCE"

        result["readiness"] = "INSUFFICIENT_EVIDENCE"

        return self.finalize(result)

    def finalize(self, result):

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if self.ethics.detect_private_information(
            str(result)
        ):
            return {"status": "PRIVATE_INFORMATION"}

        return result
