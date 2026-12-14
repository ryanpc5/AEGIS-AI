import math

from flask import (
    jsonify,
    render_template,
    request,
    session
)

from config import DATA_DIR
from core.ethics import EthicsEngine
from core.integration import IntelligenceIntegration
from core.response_security import ResponseSecurity


def register_integration_routes(
    app,
    authenticated,
    operation_lock
):

    @app.get("/integration")
    @authenticated
    def integration_dashboard():
        return render_template(
            "integration.html",
            csrf=session.get("csrf", "")
        )

    @app.get("/api/integration/status")
    @authenticated
    def integration_status():

        ethics = EthicsEngine()

        return jsonify({
            "system": "AEGIS AI",
            "module": "Intelligence Integration",
            "shutdown_active": ethics.is_shutdown(),
            "checkpoint_available": (
                DATA_DIR
                / "generative"
                / "model.pt"
            ).is_file(),
            "operation_busy": operation_lock.locked(),
            "intelligence_engines": 7,
            "evidence_integration_available": True,
            "scientific_pipeline_stages": 5,
            "answer_validation_checks": 17,
            "scientific_output_separated": True,
            "independently_verified": False,
            "external_ai_used": False,
            "automatic_training": False,
            "automatic_execution": False,
            "human_review_required": True
        })

    @app.post("/api/integration/respond")
    @authenticated
    def integration_respond():

        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "JSON object required."
            }), 400

        prompt = data.get("prompt")
        count = data.get("count", 40)
        temperature = data.get("temperature", 0.5)
        problem = data.get(
            "include_problem_solving", False
        )

        if (
            not isinstance(prompt, str)
            or not 1 <= len(prompt.strip()) <= 500
        ):
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "Enter 1 to 500 characters."
            }), 400

        if type(count) is not int or not 1 <= count <= 80:
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "Token count must be 1 to 80."
            }), 400

        if (
            type(temperature) not in (int, float)
            or not 0.1 <= temperature <= 2.0
            or not math.isfinite(temperature)
        ):
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "Temperature must be 0.1 to 2.0."
            }), 400

        if type(problem) is not bool:
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "Invalid problem-solving setting."
            }), 400

        if problem and len(prompt.strip()) < 5:
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "Problem must contain at least 5 characters."
            }), 400

        ethics = EthicsEngine()

        if ethics.is_shutdown():
            return jsonify({
                "status": "STOPPED"
            }), 409

        if ethics.detect_private_information(prompt):
            return jsonify({
                "status": "PRIVATE_INFORMATION"
            }), 400

        if not operation_lock.acquire(blocking=False):
            return jsonify({
                "status": "BUSY",
                "message": "Another operation is running."
            }), 409

        try:

            if ethics.is_shutdown():
                return jsonify({
                    "status": "STOPPED"
                }), 409

            checkpoint = (
                DATA_DIR
                / "generative"
                / "model.pt"
            )

            if not checkpoint.is_file():
                return jsonify({
                    "status": "MODEL_UNAVAILABLE"
                }), 409

            engine = IntelligenceIntegration()

            result = engine.respond(
                prompt.strip(),
                count=count,
                temperature=temperature,
                include_problem_solving=problem
            )

            if ethics.is_shutdown():
                return jsonify({
                    "status": "STOPPED"
                }), 409

            status = result.get("status")

            if status == "INTEGRATED":

                security = ResponseSecurity()
                validation = security.validate(result)

                if validation.get("allowed") is not True:
                    return jsonify({
                        "status": "RESPONSE_WITHHELD",
                        "message": (
                            "Response failed security validation."
                        )
                    }), 409

                if ethics.detect_private_information(
                    str(result)
                ):
                    return jsonify({
                        "status": "WITHHELD",
                        "message": (
                            "Response failed privacy validation."
                        )
                    }), 400

                if ethics.is_shutdown():
                    return jsonify({
                        "status": "STOPPED"
                    }), 409

                return jsonify(result)

            if status in (
                "PRIVATE_INFORMATION",
                "WITHHELD"
            ):
                return jsonify({
                    "status": status,
                    "message": "Response withheld."
                }), 400

            if status == "BLOCKED":
                return jsonify({
                    "status": "BLOCKED"
                }), 403

            return jsonify({
                "status": "RESPONSE_UNAVAILABLE",
                "message": "Integration response unavailable."
            }), 409

        except ValueError:
            return jsonify({
                "status": "INVALID_INPUT",
                "message": "Integration request could not be processed."
            }), 400

        except Exception:
            return jsonify({
                "status": "ERROR",
                "message": "Integration operation failed."
            }), 500

        finally:
            operation_lock.release()
