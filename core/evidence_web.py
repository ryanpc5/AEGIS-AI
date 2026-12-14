from flask import jsonify, request, render_template

from core.ethics import EthicsEngine
from core.evidence_intelligence import EvidenceIntelligence
from core.knowledge_library import KnowledgeLibrary


def register_evidence_routes(
    app,
    authenticated,
    operation_lock
):

    ethics = EthicsEngine()

    engine = EvidenceIntelligence(
        ethics=ethics
    )

    library = KnowledgeLibrary(
        ethics=ethics
    )

    def failure(status, message, code):

        return jsonify({
            "system": "AEGIS AI",
            "status": status,
            "message": message,
            "response_release_allowed": False,
            "scientific_answer_available": False,
            "claims": [],
            "references": []
        }), code


    @app.get("/evidence")
    @authenticated
    def evidence_dashboard():

        return render_template("evidence.html")

    @app.get("/api/evidence/status")
    @authenticated
    def evidence_status():

        result = engine.status()

        result.update({
            "status": "AVAILABLE",
            "operation_busy": operation_lock.locked(),
            "authentication_required": True,
            "operator_oversight": True
        })

        return jsonify(result)

    @app.get("/api/evidence/library")
    @authenticated
    def evidence_library():

        if ethics.is_shutdown():

            return failure(
                "STOPPED",
                "AEGIS is currently stopped.",
                503
            )

        result = library.status()

        if ethics.is_shutdown():

            return failure(
                "STOPPED",
                "AEGIS is currently stopped.",
                503
            )

        return jsonify(result)

    @app.post("/api/evidence/answer")
    @authenticated
    def evidence_answer():

        if ethics.is_shutdown():

            return failure(
                "STOPPED",
                "AEGIS is currently stopped.",
                503
            )

        if not request.is_json:

            return failure(
                "INVALID_REQUEST",
                "A JSON request is required.",
                400
            )

        payload = request.get_json(
            silent=True
        )

        if not isinstance(payload, dict):

            return failure(
                "INVALID_REQUEST",
                "Invalid request data.",
                400
            )

        if set(payload) != {"question"}:

            return failure(
                "INVALID_REQUEST",
                "Only the question field is permitted.",
                400
            )

        question = payload.get("question")

        if not isinstance(question, str):

            return failure(
                "INVALID_QUERY",
                "The question must be text.",
                400
            )

        question = question.strip()

        if not 1 <= len(question) <= 500:

            return failure(
                "INVALID_QUERY",
                "Questions must contain 1-500 characters.",
                400
            )

        if ethics.detect_private_information(
            question
        ):

            return failure(
                "PRIVATE_INFORMATION",
                "Possible private information detected.",
                400
            )

        if not operation_lock.acquire(
            blocking=False
        ):

            return failure(
                "BUSY",
                "Another intelligence operation is running.",
                409
            )

        try:

            if ethics.is_shutdown():

                return failure(
                    "STOPPED",
                    "AEGIS is currently stopped.",
                    503
                )

            result = engine.answer(question)

            if ethics.is_shutdown():

                return failure(
                    "STOPPED",
                    "AEGIS is currently stopped.",
                    503
                )

            if not isinstance(result, dict):

                return failure(
                    "INVALID_RESULT",
                    "Invalid intelligence result.",
                    500
                )

            if result.get("status") != "COMPLETED":

                return failure(
                    "EVIDENCE_OPERATION_FAILED",
                    "The evidence operation could not complete.",
                    503
                )

            if result.get(
                "validation_passed"
            ) is not True:

                return failure(
                    "VALIDATION_FAILED",
                    "Answer validation failed.",
                    500
                )

            if result.get(
                "response_release_allowed"
            ) is not True:

                return failure(
                    "RELEASE_BLOCKED",
                    "Answer release was blocked.",
                    403
                )

            if not isinstance(
                result.get("answer"), str
            ) or not result["answer"].strip():

                return failure(
                    "INVALID_ANSWER",
                    "No valid answer was produced.",
                    500
                )

            for flag in (
                "external_ai_used",
                "network_access_performed",
                "automatic_training",
                "automatic_storage",
                "independently_verified"
            ):

                if result.get(flag) is not False:

                    return failure(
                        "SAFETY_FLAG_MISMATCH",
                        "Intelligence safety verification failed.",
                        500
                    )

            if result.get(
                "human_review_required"
            ) is not True:

                return failure(
                    "REVIEW_REQUIRED",
                    "Human review protection is required.",
                    500
                )

            if ethics.detect_private_information(
                str(result)
            ):

                return failure(
                    "PRIVATE_INFORMATION",
                    "Response withheld for privacy protection.",
                    400
                )

            if ethics.is_shutdown():

                return failure(
                    "STOPPED",
                    "AEGIS is currently stopped.",
                    503
                )

            return jsonify(result)

        except Exception:

            return failure(
                "INTERNAL_ERROR",
                "The evidence operation failed safely.",
                500
            )

        finally:

            operation_lock.release()
