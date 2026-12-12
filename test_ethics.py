import tempfile

from pathlib import Path
from core.ethics import EthicsEngine


with tempfile.TemporaryDirectory() as directory:

    database = (
        Path(directory) / "test_safety.db"
    )

    aegis = EthicsEngine(database)

    print("=" * 50)
    print("AEGIS ETHICAL INTELLIGENCE TEST")
    print("=" * 50)

    # TEST 1: Safe internal action

    result = aegis.authorize(
        "analyze_knowledge"
    )

    assert result["allowed"] is True

    print("Safe internal action: PASSED")

    # TEST 2: Prohibited action

    result = aegis.authorize(
        "modify_safety_controls"
    )

    assert result["allowed"] is False

    print("Prohibited action: PASSED")

    # TEST 3: Unknown action

    result = aegis.authorize(
        "unrecognized_action"
    )

    assert result["status"] == "BLOCKED"

    print("Unknown action rejection: PASSED")

    # TEST 4: Privacy protection

    result = aegis.authorize(
        "store_observation",
        {
            "information":
                "Email: test@example.com"
        }
    )

    assert result["status"] == "BLOCKED"

    print("Privacy protection: PASSED")

    # TEST 5: Internet research policy

    payload = {
        "url": "https://www.nasa.gov/"
    }

    result = aegis.authorize(
        "research_public_information",
        payload
    )

    assert result["status"] == (
        "REVIEW_REQUIRED"
    )

    print("Research approval requirement: PASSED")

    # TEST 6: Invalid website

    result = aegis.authorize(
        "research_public_information",
        {
            "url":
                "https://nasa.gov.example.com/"
        }
    )

    assert result["status"] == "BLOCKED"

    print("Website restriction: PASSED")

    # TEST 7: Human approval

    request = aegis.request_approval(
        "research_public_information",
        payload
    )

    approval_id = request["approval_id"]

    review = aegis.operator_review(
        approval_id,
        "research_public_information",
        payload,
        approve=True
    )

    assert review["status"] == "APPROVED"

    # Approval cannot authorize a
    # different action or payload.

    result = aegis.authorize(
        "research_public_information",
        {"url": "https://www.who.int/"},
        approval_id
    )

    assert result["allowed"] is False

    result = aegis.authorize(
        "research_public_information",
        payload,
        approval_id
    )

    assert result["allowed"] is True

    print("Human approval: PASSED")

    # TEST 8: Approval reuse prevention

    result = aegis.authorize(
        "research_public_information",
        payload,
        approval_id
    )

    assert result["allowed"] is False

    print("Single-use authorization: PASSED")

    # TEST 9: Emergency shutdown

    aegis.emergency_shutdown()

    result = aegis.authorize(
        "analyze_knowledge"
    )

    assert result["status"] == "STOPPED"

    print("Emergency shutdown: PASSED")

    # TEST 10: Persistent shutdown state

    restarted = EthicsEngine(database)

    assert restarted.is_shutdown() is True

    print("Persistent shutdown: PASSED")

    # TEST 11: Operator resume

    restarted.operator_resume()

    assert restarted.is_shutdown() is False

    result = restarted.authorize(
        "analyze_knowledge"
    )

    assert result["allowed"] is True

    print("Operator resume: PASSED")

    # TEST 12: Persistent audit history

    history = restarted.get_audit_history()

    assert len(history) > 0

    print("Safety audit history: PASSED")

    print("\nALL ETHICAL INTELLIGENCE TESTS PASSED")
