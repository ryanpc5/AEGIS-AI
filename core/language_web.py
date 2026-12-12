import threading

from flask import (
    jsonify,
    render_template,
    request,
    session
)

from config import RESEARCH_TOPICS
from core.language import LanguageIntelligence
from core.vocabulary import Vocabulary
from core.language_neural import (
    LanguageClassifier,
    INPUT_SIZE
)
from core.semantics import INTENTS


def register_language_routes(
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

        return (
            data if isinstance(data, dict)
            else {}
        )

    def valid_message(message):

        return (
            isinstance(message, str)
            and 1 <= len(message.strip()) <= 500
        )

    def perform(action, allow_stopped=False):

        if not operation_lock.acquire(
            blocking=False
        ):

            return jsonify({
                "status": "BUSY",
                "message": "Another operation is running."
            }), 409

        try:

            language = LanguageIntelligence()

            if (
                not allow_stopped
                and language.ethics.is_shutdown()
            ):

                return jsonify({
                    "status": "STOPPED"
                }), 409

            return jsonify(action(language))

        except Exception:

            app.logger.exception(
                "Language operation failed"
            )

            return jsonify({
                "status": "ERROR",
                "message": "Check the server terminal."
            }), 500

        finally:

            operation_lock.release()

    def communication():

        message = payload().get("message")

        if not valid_message(message):

            return jsonify({
                "status": "INVALID_MESSAGE",
                "message":
                    "Enter 1 to 500 characters."
            }), 400

        def action(language):

            previous = session.get(
                "language_topic"
            )

            result = language.respond(
                message,
                previous_topic=previous
            )

            if result.get("status") == "RESPONDED":

                topic = result.get("topic")

                if topic in RESEARCH_TOPICS:

                    session["language_topic"] = topic

            result["conversation_topic"] = (
                session.get("language_topic")
            )

            return result

        return perform(action)

    @app.get("/language")
    @authenticated
    def language_page():

        return render_template(
            "language.html",
            csrf=session["csrf"],
            intents=INTENTS
        )

    @app.get("/api/language/status")
    @authenticated
    def language_status():

        with state_lock:

            current = dict(runtime)

        if current["running"]:

            return jsonify({
                "status": "TRAINING",
                "runtime": current
            })

        def action(language):

            vocabulary = Vocabulary()
            classifier = LanguageClassifier()

            return {
                "status": "READY",
                "shutdown_active":
                    language.ethics.is_shutdown(),

                "parameters":
                    (INPUT_SIZE + 1) * len(INTENTS),

                "intent_count": len(INTENTS),

                "research_domains":
                    len(RESEARCH_TOPICS),

                "vocabulary":
                    vocabulary.status(),

                "training_readiness":
                    classifier.readiness(),

                "model_saved":
                    classifier.model_file.exists(),

                "conversation_topic":
                    session.get("language_topic"),

                "external_ai_used": False,

                "runtime": current
            }

        return perform(
            action,
            allow_stopped=True
        )

    @app.post("/api/language/chat")
    @authenticated
    def language_chat():

        return communication()

    @app.post("/api/language/analyze")
    @authenticated
    def language_analyze():

        message = payload().get("message")

        if not valid_message(message):

            return jsonify({
                "status": "INVALID_MESSAGE"
            }), 400

        def action(language):

            if language.ethics.detect_private_information(
                message
            ):

                return {
                    "status": "PRIVATE_INFORMATION"
                }

            permission = language.ethics.authorize(
                "analyze_knowledge",
                {"operation": "language_analysis"}
            )

            if not permission["allowed"]:
                return permission

            return {
                "status": "ANALYZED",
                "analysis": language.semantics.analyze(
                    message,
                    session.get("language_topic")
                )
            }

        return perform(action)

    @app.get("/api/language/vocabulary")
    @authenticated
    def language_vocabulary():

        return perform(
            lambda language: Vocabulary().status(),
            allow_stopped=True
        )

    @app.post("/api/language/vocabulary/learn")
    @authenticated
    def language_vocabulary_learn():

        data = payload()

        text = data.get("text")

        if (
            not valid_message(text)
            or data.get("confirm") is not True
        ):

            return jsonify({
                "status": "INVALID_REQUEST"
            }), 400

        return perform(
            lambda language: Vocabulary().learn(
                text,
                operator_enabled=True
            )
        )

    @app.post("/api/language/example")
    @authenticated
    def language_example():

        data = payload()

        text = data.get("text")
        intent = data.get("intent")

        if (
            not valid_message(text)
            or intent not in INTENTS
            or data.get("confirm") is not True
        ):

            return jsonify({
                "status": "INVALID_EXAMPLE"
            }), 400

        return perform(
            lambda language:
                LanguageClassifier().record_example(
                    text,
                    intent,
                    operator_enabled=True
                )
        )

    @app.post("/api/language/predict")
    @authenticated
    def language_predict():

        text = payload().get("text")

        if not valid_message(text):

            return jsonify({
                "status": "INVALID_MESSAGE"
            }), 400

        return perform(
            lambda language:
                LanguageClassifier().predict(text)
        )

    @app.post("/api/language/context/clear")
    @authenticated
    def language_context_clear():

        session.pop("language_topic", None)

        return jsonify({
            "status": "CLEARED"
        })

    def training_worker(epochs):

        try:

            classifier = LanguageClassifier()

            result = classifier.train(
                epochs=epochs,
                operator_enabled=True
            )

            with state_lock:

                runtime["result"] = result

        except Exception:

            app.logger.exception(
                "Language training failed"
            )

            with state_lock:

                runtime["error"] = (
                    "Training failed. Check terminal."
                )

        finally:

            with state_lock:

                runtime["running"] = False

            operation_lock.release()

    @app.post("/api/language/train")
    @authenticated
    def language_train():

        data = payload()

        epochs = data.get("epochs", 100)

        if (
            data.get("confirm") is not True
            or type(epochs) is not int
            or not 1 <= epochs <= 500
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

            classifier = LanguageClassifier()

            if classifier.ethics.is_shutdown():

                return jsonify({
                    "status": "STOPPED"
                }), 409

            readiness = classifier.readiness()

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
                "Could not start language training"
            )

            with state_lock:

                runtime["running"] = False

            return jsonify({
                "status": "ERROR"
            }), 500

        finally:

            if not handed_off:

                operation_lock.release()

    # Upgrade the existing communication endpoint.
    # Preserve its URL and authentication requirements.

    matches = [
        rule
        for rule in app.url_map.iter_rules()
        if rule.rule == "/api/communicate"
        and "POST" in rule.methods
    ]

    if len(matches) == 1:

        endpoint = matches[0].endpoint

        app.view_functions[endpoint] = (
            authenticated(communication)
        )

    elif len(matches) > 1:

        raise RuntimeError(
            "Multiple communication routes found."
        )
