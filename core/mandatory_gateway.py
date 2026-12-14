from copy import deepcopy

from flask import jsonify, request

from core.ethics import EthicsEngine
from core.evidence_bridge import EvidenceBridge
from core.gateway_release import GatewayRelease


class MandatoryGateway:

    VERSION = "2.0.0"

    ROUTES = (
        "/api/communicate",
        "/api/language/chat",
        "/api/conversation/chat"
    )

    def __init__(
        self,
        ethics=None,
        bridge=None,
        validator=None
    ):

        self.ethics = (
            ethics if ethics is not None
            else EthicsEngine()
        )

        self.bridge = (
            bridge if bridge is not None
            else EvidenceBridge(
                ethics=self.ethics
            )
        )

        self.validator = (
            validator if validator is not None
            else GatewayRelease(
                ethics=self.ethics
            )
        )

    def status(self):

        return {
            "system": "AEGIS AI",
            "module": "Mandatory Communication Gateway",
            "version": self.VERSION,
            "bridge_version": self.bridge.VERSION,
            "validator_version": self.validator.VERSION,
            "shutdown_active": self.ethics.is_shutdown(),
            "legacy_response_fallback": False,
            "independent_routing_required": True,
            "release_validation_required": True,
            "trusted_context_connected": False,
            "external_ai_used": False,
            "automatic_training": False,
            "automatic_storage": False
        }

    def failure(self, status, message, code):

        return jsonify({
            "system": "AEGIS AI",
            "status": status,
            "error": message,
            "response_release_allowed": False,
            "scientific_answer_available": False,
            "claims": [],
            "references": []
        }), code

    def communicate(self, operation_lock):

        acquired = False

        try:

            if self.ethics.is_shutdown():

                return self.failure(
                    "STOPPED",
                    "Emergency shutdown active.",
                    423
                )

            payload = request.get_json(
                silent=True
            )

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
                    "Enter a valid message.",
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

            acquired = operation_lock.acquire(
                blocking=False
            )

            if not acquired:

                return self.failure(
                    "BUSY",
                    "Another intelligence operation is running.",
                    409
                )

            if self.ethics.is_shutdown():

                return self.failure(
                    "STOPPED",
                    "Emergency shutdown active.",
                    423
                )

            permission = self.ethics.authorize(
                "analyze_knowledge",
                {
                    "operation":
                        "mandatory_gateway_communication"
                }
            )

            if permission.get("allowed") is not True:

                return self.failure(
                    "BLOCKED",
                    "Communication authorization denied.",
                    403
                )

            # No upstream language answer is generated.
            # This is an internal compatibility envelope.

            original = {
                "status": "RESPONDED",
                "intent": "unknown",
                "response": "",
                "analysis": {},
                "context_used": False,
                "scientific_library_used": False
            }

            result = deepcopy(
                self.bridge.enhance(
                    message,
                    original
                )
            )

            if self.ethics.is_shutdown():

                return self.failure(
                    "STOPPED",
                    "Emergency shutdown active.",
                    423
                )

            if not isinstance(result, dict):

                return self.failure(
                    "INVALID_RESPONSE",
                    "Invalid bridge response.",
                    500
                )

            if result.get("status") != "RESPONDED":

                return self.failure(
                    "RESPONSE_WITHHELD",
                    "Communication could not be safely completed.",
                    503
                )

            validation = self.validator.validate(
                message,
                result
            )

            if not isinstance(validation, dict):

                return self.failure(
                    "VALIDATION_FAILED",
                    "Invalid release validation.",
                    500
                )

            if (
                validation.get("status") != "VALIDATED"
                or validation.get("allowed") is not True
                or validation.get(
                    "response_release_allowed"
                ) is not True
            ):

                return self.failure(
                    "VALIDATION_FAILED",
                    "Response withheld by gateway validation.",
                    503
                )

            if validation.get(
                "routing_decision"
            ) != result.get("routing_decision"):

                return self.failure(
                    "ROUTING_MISMATCH",
                    "Response routing validation failed.",
                    503
                )

            if validation.get(
                "scientific_answer_available"
            ) is not result.get(
                "scientific_answer_available"
            ):

                return self.failure(
                    "AVAILABILITY_MISMATCH",
                    "Evidence availability validation failed.",
                    503
                )

            # Construct an explicit response envelope.
            # Do not restore legacy answers or metadata.

            allowed_fields = (
                "system",
                "status",
                "response",
                "intent",
                "topic",
                "communication_path",
                "routing_decision",
                "routing_reason",
                "independent_routing_used",
                "bridge_release_validated",
                "bridge_release",
                "evidence_pipeline_used",
                "evidence_response_locked",
                "response_release_allowed",
                "validation_passed",
                "scientific_answer_available",
                "scientific_library_used",
                "claims",
                "references",
                "uncertainty",
                "evidence_intelligence",
                "independently_verified",
                "human_review_required",
                "external_ai_used",
                "network_access_performed",
                "automatic_training",
                "automatic_storage",
                "automatic_memory_storage"
            )

            released = {
                key: result[key]
                for key in allowed_fields
                if key in result
            }

            released.update({
                "analysis": {},
                "evidence": [],
                "context_used": False,
                "conversation_topic": None,
                "recalled_memories": [],
                "long_term_memory_used": False,
                "communication_gateway": True,
                "mandatory_gateway": True,
                "gateway_version": self.VERSION,
                "gateway_release_validated": True
            })

            if self.ethics.detect_private_information(
                str(released)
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

            return jsonify(released), 200

        except Exception:

            return self.failure(
                "GATEWAY_ERROR",
                "Communication failed safely.",
                500
            )

        finally:

            if acquired:
                operation_lock.release()


def register_mandatory_gateway(
    app,
    authenticated,
    operation_lock,
    gateway=None
):

    if not callable(authenticated):

        raise RuntimeError(
            "Authentication decorator required."
        )

    if gateway is None:
        gateway = MandatoryGateway()

    endpoints = []

    # Verify every route before replacing any handler.

    for url in gateway.ROUTES:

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

        endpoints.append(
            matches[0].endpoint
        )

    if len(set(endpoints)) != len(endpoints):

        raise RuntimeError(
            "Duplicate communication endpoints."
        )

    if app.extensions.get(
        "aegis_mandatory_gateway"
    ) is not None:

        raise RuntimeError(
            "Mandatory gateway already registered."
        )

    def handler():

        return gateway.communicate(
            operation_lock
        )

    secured_handler = authenticated(handler)

    for endpoint in endpoints:

        app.view_functions[endpoint] = (
            secured_handler
        )

    app.extensions[
        "aegis_mandatory_gateway"
    ] = gateway

    return gateway
