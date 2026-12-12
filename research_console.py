import json
from core.research import ResearchEngine


def main():
    aegis = ResearchEngine()

    print("=" * 55)
    print("AEGIS AI - INDEPENDENT RESEARCH CONSOLE")
    print("=" * 55)

    if aegis.ethics.is_shutdown():
        print("Emergency shutdown is active.")
        return

    plan = aegis.plan_research()

    if plan["status"] != "PLANNED":
        print(plan)
        return

    print("\nRecommended topic:", plan["topic"])

    topic = input(
        "Enter research topic or press Enter: "
    ).strip() or plan["topic"]

    plan = aegis.plan_research(topic)

    if plan["status"] != "PLANNED":
        print(plan)
        return

    print("\nSuggested websites:")

    for url in plan["candidate_urls"]:
        print(url)

    websites = plan["candidate_urls"]
    default_url = websites[0] if websites else ""

    url = input(
        "\nEnter website URL or press Enter "
        "to use the recommended website: "
    ).strip() or default_url

    if not url:
        print("No website selected.")
        return

    print("Selected website:", url)

    request = aegis.request_research(url)

    if request["status"] != "PENDING":
        print(request)
        return

    approval_id = request["approval_id"]

    print("Proposed website:", url)

    answer = input(
        "Authorize retrieval? (yes/no): "
    ).strip().lower()

    review = aegis.ethics.operator_review(
        approval_id,
        "research_public_information",
        {"url": url},
        approve=(answer == "yes")
    )

    if review["status"] != "APPROVED":
        print("Research not authorized.")
        return

    print("\nRetrieving webpage...")

    report = aegis.research(
        topic, url, approval_id
    )

    if report["status"] != "REVIEW_REQUIRED":
        print(json.dumps(report, indent=2))
        return

    print(
        "\nObservations found:",
        report["observations_found"]
    )

    for candidate in report["candidates"]:

        if aegis.ethics.is_shutdown():
            print("Research stopped.")
            return

        print("\n" + "-" * 50)
        print("UNVERIFIED OBSERVATION")
        print(candidate["information"])
        print("Source:", candidate["source"])
        print("Confidence:", candidate["confidence"])

        request = aegis.request_storage(candidate)

        if request["status"] != "PENDING":
            print(request)
            continue

        approval_id = request["approval_id"]

        answer = input(
            "Store observation? (yes/no): "
        ).strip().lower()

        review = aegis.ethics.operator_review(
            approval_id,
            "store_observation",
            aegis.observation_payload(candidate),
            approve=(answer == "yes")
        )

        if review["status"] == "APPROVED":
            result = aegis.store_observation(
                candidate, approval_id
            )
            print(result["status"])
        else:
            print("Observation rejected.")

    print("\nAnalyzing knowledge...")

    analysis = aegis.analyze_research(topic)

    print(json.dumps(analysis, indent=2))

    print("\nResearch session completed.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nResearch session cancelled.")
