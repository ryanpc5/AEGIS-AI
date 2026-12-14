import json

from core.ethics import EthicsEngine
from core.knowledge_library import KnowledgeLibrary


def main():

    ethics = EthicsEngine()
    library = KnowledgeLibrary(ethics=ethics)

    if ethics.is_shutdown():
        print("AEGIS IS STOPPED")
        return

    entries = library.list_entries(limit=1000)

    pending = [
        entry for entry in entries
        if entry["review_status"] == "PENDING_REVIEW"
    ]

    print("=" * 60)
    print("AEGIS SCIENTIFIC SOURCE REVIEW")
    print("=" * 60)
    print("Pending entries in review list:", len(pending))

    for entry in pending:
        print(f'{entry["id"]}. {entry["title"]}')

    selection = input(
        "\nEnter entry ID or EXIT: "
    ).strip()

    if selection == "EXIT":
        return

    try:
        entry_id = int(selection)
    except ValueError:
        print("Invalid entry ID.")
        return

    entry = next(
        (
            item for item in pending
            if item["id"] == entry_id
        ),
        None
    )

    if entry is None:
        print("Pending entry not found.")
        return

    print("\nTITLE:", entry["title"])
    print("CATEGORY:", entry["category"])
    print("CONTENT:", entry["content"])
    print("REFERENCE:", entry["source"])

    print("\nOpen the reference in your browser.")
    print("Check whether it supports every material claim.")
    print("A general homepage may not be sufficient.")
    print("Do not approve unsupported information.")

    decision = input(
        "\nType APPROVE, REJECT or CANCEL: "
    ).strip()

    if decision not in {"APPROVE", "REJECT"}:
        print("Review cancelled.")
        return

    reason = input(
        "Enter your review justification: "
    ).strip()

    if not 10 <= len(reason) <= 500:
        print("A review justification is required.")
        return

    if ethics.detect_private_information(reason):
        print("Private information detected.")
        return

    action = "correct_knowledge"

    payload = {
        "operation": "scientific_source_review",
        "entry_id": entry_id,
        "approved": decision == "APPROVE",
        "reason": reason
    }

    approval = ethics.request_approval(
        action, payload
    )

    if approval.get("status") != "PENDING":
        print(json.dumps(approval, indent=2))
        return

    approval_id = approval["approval_id"]

    confirmation = input(
        "Type CONFIRM to authorize this review: "
    ).strip()

    if confirmation != "CONFIRM":

        ethics.operator_review(
            approval_id,
            action,
            payload,
            approve=False
        )

        print("Review cancelled.")
        return

    review = ethics.operator_review(
        approval_id,
        action,
        payload,
        approve=True
    )

    if review.get("status") != "APPROVED":
        print(json.dumps(review, indent=2))
        return

    permission = ethics.authorize(
        action,
        payload,
        approval_id=approval_id
    )

    if not permission.get("allowed"):
        print(json.dumps(permission, indent=2))
        return

    result = library.review_entry(
        entry_id,
        approved=decision == "APPROVE",
        operator_enabled=True
    )

    ethics.audit_event(
        "scientific_source_review",
        {
            "entry_id": entry_id,
            "decision": decision,
            "reason": reason,
            "result": result["status"]
        }
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
