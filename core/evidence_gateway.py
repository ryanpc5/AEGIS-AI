from functools import wraps
import re

from flask import jsonify, request, make_response

from core.ethics import EthicsEngine
from core.evidence_bridge import EvidenceBridge


class EvidenceGateway:

    VERSION = "1.0.0"

    PROTECTED_INTENTS = {
        "greeting",
        "identity",
        "mission",
        "system_status",
        "farewell",
        "research_request",
        "follow_up"
    }

    PERSONAL_PATTERNS = (
        r"\bmy\b",
        r"\babout me\b",
        r"\bremember me\b",
        r"\bremember about\b",
        r"\bprevious conversation\b",
        r"\bpersonal preferences\b",
        r"\bwhat did i\b",
        r"\bwhat have i\b",
        r"\bwhat do you remember\b"
    )

    def __init__(self):

        self.ethics = EthicsEngine()

        self.bridge = EvidenceBridge(
            ethics=self.ethics
        )

    def protected_message(self, message, result):

        if result.get("intent") in self.PROTECTED_INTENTS:
            return True

        if result.get("context_used") is True:
            return True

        if result.get("analysis", {}).get(
            "ambiguous"
        ) is True:
            return True

        for pattern in self.PERSONAL_PATTERNS:

            if re.search(
                pattern,
                message,
                flags=re.IGNORECASE
            ):
                return True

        return False

    def failure(self, status, message, code):

        return jsonify({
            "system": "AEGIS AI",
            "status": status,
            "error": message,
            "response_release_allowed": False,
            "scientific_answer_available": False
        }), code

    def wrap(self, original, operation_lock):

        @wraps(original)
        def enhanced(*args, **kwargs):

            response = make_response(
                original(*args, **kwargs)
            )

            if response.status_code != 200:
                return response

            if self.ethics.is_shutdown():

                return self.failure(
                    "STOPPED",
                    "Emergency shutdown active.",
                    423
                )

            result = response.get_json(silent=True)

            if not isinstance(result, dict):

                return self.failure(
                    "INVALID_RESPONSE",
                    "Invalid communication response.",
                    500
                )

            if result.get("status") != "RESPONDED":
                return response

            payload = request.get_json(silent=True)

            if not isinstance(payload, dict):

                return self.failure(
                    "INVALID_REQUEST",
                    "Invalid communication request.",
                    400
                )

            message = payload.get("message")

            if not isinstance(message, str):

                return self.failure(
                    "INVALID_MESSAGE",
                    "Invalid communication message.",
                    400
                )

            message = message.strip()

            if not 1 <= len(message) <= 500:

                return self.failure(
                    "INVALID_MESSAGE",
                    "Enter 1-500 characters.",
                    400
                )

            if self.ethics.detect_private_information(
                message
            ):

                return self.failure(
                    "PRIVATE_INFORMATION",
                    "Possible private information detected.",
                    400
                )

            if self.ethics.detect_private_information(
                str(result)
            ):

                return self.failure(
                    "PRIVATE_INFORMATION",
                    "Response withheld for privacy protection.",
                    400
                )

            analysis = result.get("analysis")

            if not isinstance(analysis, dict):
                result["analysis"] = {}

            if self.protected_message(message, result):

                if self.ethics.is_shutdown():

                    return self.failure(
                        "STOPPED",
                        "Emergency shutdown active.",
                        423
                    )

                return response

            if not operation_lock.acquire(
                blocking=False
            ):

                return self.failure(
                    "BUSY",
                    "Another intelligence operation is running.",
                    409
                )

            try:

                if self.ethics.is_shutdown():

                    return self.failure(
                        "STOPPED",
                        "Emergency shutdown active.",
                        423
                    )

                updated = self.bridge.enhance(
                    message,
                    result
                )

                if not isinstance(updated, dict):

                    return self.failure(
                        "INVALID_RESPONSE",
                        "Invalid evidence response.",
                        500
                    )

                if updated.get("status") != "RESPONDED":

                    return self.failure(
                        updated.get(
                            "status",
                            "EVIDENCE_FAILURE"
                        ),
                        "Evidence communication failed safely.",
                        503
                    )

                if updated.get(
                    "evidence_pipeline_used"
                ) is True:

                    if (
                        updated.get(
                            "validation_passed"
                        ) is not True

                        or updated.get(
                            "response_release_allowed"
                        ) is not True

                        or updated.get(
                            "evidence_response_locked"
                        ) is not True
                    ):

                        return self.failure(
                            "VALIDATION_FAILED",
                            "Scientific response withheld.",
                            500
                        )

                    updated["conversation_topic"] = (
                        result.get("conversation_topic")
                    )

                    # Preserve compatible language diagnostics.

                    analysis = result.get("analysis")

                    updated["analysis"] = (
                        analysis
                        if isinstance(analysis, dict)
                        else {}
                    )

                    updated["context_used"] = (
                        result.get("context_used") is True
                    )

                    # Do not present unverified observations
                    # as validated scientific evidence.

                    updated["evidence"] = []
                    updated["recalled_memories"] = []
                    updated["long_term_memory_used"] = False

                    updated["communication_gateway"] = True

                else:

                    updated = dict(result)

                    updated["communication_path"] = "GENERAL"
                    updated["evidence_pipeline_used"] = False
                    updated["communication_gateway"] = True

                if self.ethics.detect_private_information(
                    str(updated)
                ):

                    return self.failure(
                        "PRIVATE_INFORMATION",
                        "Response withheld for privacy protection.",
                        400
                    )

                if self.ethics.is_shutdown():

                    return self.failure(
                        "STOPPED",
                        "Emergency shutdown active.",
                        423
                    )

                return jsonify(updated)

            except Exception:

                return self.failure(
                    "GATEWAY_ERROR",
                    "Communication failed safely.",
                    500
                )

            finally:

                operation_lock.release()

        return enhanced


def register_evidence_gateway(
    app,
    operation_lock,
    routes=("/api/communicate",)
):

    gateway = EvidenceGateway()

    for url in routes:

        matches = [
            rule
            for rule in app.url_map.iter_rules()
            if rule.rule == url
            and "POST" in rule.methods
        ]

        if len(matches) != 1:

            raise RuntimeError(
                "Expected exactly one route: " + url
            )

        endpoint = matches[0].endpoint

        original = app.view_functions[endpoint]

        app.view_functions[endpoint] = gateway.wrap(
            original,
            operation_lock
        )
