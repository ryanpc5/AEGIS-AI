import threading
import math

from flask import (
    jsonify,
    render_template,
    request,
    session
)

from core.neural_training import NeuralTrainer


def register_neural_routes(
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

    def training_worker(epochs):
        try:
            trainer = NeuralTrainer()

            result = trainer.train(
                epochs=epochs,
                operator_enabled=True
            )

            with state_lock:
                runtime["result"] = result

        except Exception as exc:
            with state_lock:
                runtime["error"] = type(exc).__name__

        finally:
            with state_lock:
                runtime["running"] = False

            operation_lock.release()

    @app.get("/neural")
    @authenticated
    def neural_page():
        return render_template(
            "neural.html",
            csrf=session["csrf"]
        )

    @app.get("/api/neural/status")
    @authenticated
    def neural_status():
        with state_lock:
            current = dict(runtime)

        if not operation_lock.acquire(blocking=False):
            return jsonify({
                "status": "BUSY",
                "runtime": current
            })

        try:
            trainer = NeuralTrainer()
            result = trainer.status()
            result["runtime"] = current

            return jsonify(result)

        finally:
            operation_lock.release()

    @app.post("/api/neural/train")
    @authenticated
    def neural_train():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Invalid request"
            }), 400

        epochs = data.get("epochs", 1000)

        if data.get("confirm") is not True:
            return jsonify({
                "error": "Authorization required"
            }), 400

        if type(epochs) is not int or not 1 <= epochs <= 5000:
            return jsonify({
                "error": "Epoch limit is 1 to 5000"
            }), 400

        if not operation_lock.acquire(blocking=False):
            return jsonify({
                "error": "AEGIS is busy"
            }), 409

        if aegis.ethics.is_shutdown():
            operation_lock.release()

            return jsonify({
                "error": "Emergency shutdown active"
            }), 409

        with state_lock:
            runtime["running"] = True
            runtime["result"] = None
            runtime["error"] = None

        worker = threading.Thread(
            target=training_worker,
            args=(epochs,),
            daemon=True
        )

        try:
            worker.start()

        except Exception:
            with state_lock:
                runtime["running"] = False

            operation_lock.release()
            raise

        return jsonify({
            "status": "STARTED",
            "epochs": epochs
        })

    @app.post("/api/neural/predict")
    @authenticated
    def neural_predict():
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Invalid request"
            }), 400

        inputs = data.get("inputs")

        if not isinstance(inputs, list) or len(inputs) != 8:
            return jsonify({
                "error": "Exactly eight inputs required"
            }), 400

        if any(
            type(x) not in (int, float)
            or not math.isfinite(x)
            or not 0 <= x <= 1
            for x in inputs
        ):
            return jsonify({
                "error": "Inputs must be between 0 and 1"
            }), 400

        if not operation_lock.acquire(blocking=False):
            return jsonify({
                "error": "AEGIS is busy"
            }), 409

        try:
            if aegis.ethics.is_shutdown():
                return jsonify({
                    "error": "Emergency shutdown active"
                }), 409

            trainer = NeuralTrainer()

            activations = trainer.network.forward(inputs)
            prediction = activations[-1][0]

            return jsonify({
                "inputs": inputs,
                "prediction": prediction,
                "classification": int(prediction >= 0.5),
                "activations": activations,
                "task": "XOR demonstration"
            })

        finally:
            operation_lock.release()

    @app.get("/api/neural/weights")
    @authenticated
    def neural_weights():
        if not operation_lock.acquire(blocking=False):
            return jsonify({
                "error": "AEGIS is busy"
            }), 409

        try:
            trainer = NeuralTrainer()
            network = trainer.network

            return jsonify({
                "architecture": network.architecture,
                "weights": network.weights,
                "biases": network.biases,
                "parameters": network.parameter_count(),
                "read_only": True
            })

        finally:
            operation_lock.release()
