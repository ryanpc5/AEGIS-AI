import threading

from flask import (
    jsonify,
    render_template,
    request,
    session
)

from config import RESEARCH_TOPICS
from core.hybrid import HybridIntelligence


def register_hybrid_routes(
    app,
    authenticated,
    operation_lock,
    aegis
):

    state_lock = threading.RLock()

    runtime = {
        "running": False,
        "result": None,
        "error": None
    }

    def payload():
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}

    def perform(action, require_ready=True):

        if not operation_lock.acquire(
            blocking=False
        ):
            return jsonify({
                "status": "BUSY"
            }), 409

        try:

            hybrid = HybridIntelligence()

            if (
                require_ready
                and hybrid.ethics.is_shutdown()
            ):
                return jsonify({
                    "status": "STOPPED"
                }), 409

            return jsonify(action(hybrid))

        except Exception:
            app.logger.exception(
                "Hybrid operation failed"
            )

            return jsonify({
                "status": "ERROR",
                "message": "Check server terminal."
            }), 500

        finally:
            operation_lock.release()

    @app.get("/hybrid")
    @authenticated
    def hybrid_page():

        return render_template(
            "hybrid.html",
            csrf=session["csrf"],
            topics=RESEARCH_TOPICS
        )

    @app.get("/api/hybrid/status")
    @authenticated
    def hybrid_status():

        with state_lock:
            current = dict(runtime)

        if current["running"]:
            return jsonify({
                "status": "TRAINING",
                "runtime": current
            })

        def action(hybrid):

            result = hybrid.status()
            result["runtime"] = current

            return result

        return perform(
            action,
            require_ready=False
        )

    @app.post("/api/hybrid/analyze")
    @authenticated
    def hybrid_analyze():

        topic = payload().get("topic")

        if topic not in RESEARCH_TOPICS:
            return jsonify({
                "status": "INVALID_TOPIC"
            }), 400

        return perform(
            lambda hybrid: hybrid.recommend(topic)
        )

    @app.get("/api/hybrid/rank")
    @authenticated
    def hybrid_rank():

        return perform(
            lambda hybrid: hybrid.rank_topics()
        )

    @app.post("/api/hybrid/feedback")
    @authenticated
    def hybrid_feedback():

        data = payload()

        topic = data.get("topic")
        useful = data.get("useful")

        if (
            topic not in RESEARCH_TOPICS
            or type(useful) is not bool
            or data.get("confirm") is not True
        ):
            return jsonify({
                "status": "INVALID_FEEDBACK"
            }), 400

        return perform(
            lambda hybrid: hybrid.record_feedback(
                topic,
                useful,
                operator_enabled=True
            )
        )

    @app.get("/api/hybrid/history")
    @authenticated
    def hybrid_history():

        return perform(
            lambda hybrid: {
                "history": hybrid.history()[-100:]
            },
            require_ready=False
        )

    def training_worker(epochs):

        try:

            hybrid = HybridIntelligence()

            result = hybrid.train(
                epochs=epochs,
                operator_enabled=True
            )

            with state_lock:
                runtime["result"] = result

        except Exception:

            app.logger.exception(
                "Hybrid training failed"
            )

            with state_lock:
                runtime["error"] = (
                    "Training failed. Check terminal."
                )

        finally:

            with state_lock:
                runtime["running"] = False

            operation_lock.release()

    @app.post("/api/hybrid/train")
    @authenticated
    def hybrid_train():

        data = payload()
        epochs = data.get("epochs", 1000)

        if (
            data.get("confirm") is not True
            or type(epochs) is not int
            or not 1 <= epochs <= 2000
        ):
            return jsonify({
                "status": "INVALID_REQUEST"
            }), 400

        if not operation_lock.acquire(
            blocking=False
        ):
            return jsonify({
                "status": "BUSY"
            }), 409

        handed_off = False

        try:

            hybrid = HybridIntelligence()

            if hybrid.ethics.is_shutdown():
                return jsonify({
                    "status": "STOPPED"
                }), 409

            readiness = hybrid.training_readiness()

            if not readiness["ready"]:
                return jsonify({
                    "status": "INSUFFICIENT_EXAMPLES",
                    "readiness": readiness
                }), 409

            with state_lock:

                runtime.update({
                    "running": True,
                    "result": None,
                    "error": None
                })

            worker = threading.Thread(
                target=training_worker,
                args=(epochs,),
                daemon=True
            )

            worker.start()
            handed_off = True

            return jsonify({
                "status": "STARTED",
                "epochs": epochs
            })

        except Exception:

            app.logger.exception(
                "Could not start hybrid training"
            )

            with state_lock:
                runtime["running"] = False

            return jsonify({
                "status": "ERROR"
            }), 500

        finally:

            if not handed_off:
                operation_lock.release()
