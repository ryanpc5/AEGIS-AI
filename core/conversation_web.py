from flask import (
    jsonify,
    render_template,
    request,
    session
)

from config import RESEARCH_TOPICS

from core.conversation_memory import (
    ConversationMemory,
    MEMORY_TYPES
)

from core.memory_language import MemoryLanguage


def register_conversation_routes(
    app,
    authenticated,
    operation_lock
):

    def payload():

        data = request.get_json(silent=True)

        return (
            data if isinstance(data, dict)
            else {}
        )

    def perform(action):

        if not operation_lock.acquire(
            blocking=False
        ):

            return jsonify({
                "status": "BUSY"
            }), 409

        try:

            return jsonify(action())

        except ValueError as error:

            return jsonify({
                "status": "INVALID_REQUEST",
                "message": str(error)
            }), 400

        except Exception:

            app.logger.exception(
                "Conversational memory operation failed"
            )

            return jsonify({
                "status": "ERROR",
                "message": "Check server terminal."
            }), 500

        finally:

            operation_lock.release()

    @app.get("/conversation")
    @authenticated
    def conversation_page():

        return render_template(
            "conversation.html",
            csrf=session["csrf"]
        )

    @app.get("/api/conversation/status")
    @authenticated
    def conversation_status():

        return perform(
            lambda: ConversationMemory().status()
        )

    @app.get("/api/conversation/list")
    @authenticated
    def conversation_list():

        return perform(
            lambda: {
                "memories":
                    ConversationMemory().list_memories()
            }
        )

    @app.post("/api/conversation/save")
    @authenticated
    def conversation_save():

        data = payload()

        if data.get("confirm") is not True:

            return jsonify({
                "status": "CONFIRMATION_REQUIRED"
            }), 400

        return perform(
            lambda: ConversationMemory().remember(
                data.get("category"),
                data.get("topic"),
                data.get("content"),
                data.get("importance", 0.5),
                operator_enabled=True
            )
        )

    @app.post("/api/conversation/recall")
    @authenticated
    def conversation_recall():

        query = payload().get("query")

        return perform(
            lambda: {
                "memories":
                    ConversationMemory().recall(query)
            }
        )

    @app.post("/api/conversation/correct")
    @authenticated
    def conversation_correct():

        data = payload()

        if (
            data.get("confirm") is not True
            or type(data.get("id")) is not int
            or data["id"] < 1
        ):

            return jsonify({
                "status": "INVALID_REQUEST"
            }), 400

        return perform(
            lambda: ConversationMemory().correct(
                data["id"],
                data.get("content"),
                operator_enabled=True
            )
        )

    @app.post("/api/conversation/delete")
    @authenticated
    def conversation_delete():

        data = payload()

        if (
            data.get("confirm") is not True
            or type(data.get("id")) is not int
            or data["id"] < 1
        ):

            return jsonify({
                "status": "INVALID_REQUEST"
            }), 400

        return perform(
            lambda: ConversationMemory().forget(
                data["id"],
                operator_enabled=True
            )
        )

    @app.post("/api/conversation/clear")
    @authenticated
    def conversation_clear():

        data = payload()

        if (
            data.get("confirm") is not True
            or data.get("confirmation")
            != "DELETE ALL MEMORIES"
        ):

            return jsonify({
                "status": "CONFIRMATION_REQUIRED"
            }), 400

        return perform(
            lambda: ConversationMemory().clear(
                data["confirmation"],
                operator_enabled=True
            )
        )

    def communication():

        message = payload().get("message")

        if (
            not isinstance(message, str)
            or not 1 <= len(message.strip()) <= 500
        ):

            return jsonify({
                "status": "INVALID_MESSAGE"
            }), 400

        def action():

            intelligence = MemoryLanguage()

            result = intelligence.respond(
                message,
                session.get("language_topic")
            )

            if (
                result.get("status") == "RESPONDED"
                and result.get("topic")
                in RESEARCH_TOPICS
            ):

                session["language_topic"] = (
                    result["topic"]
                )

            result["conversation_topic"] = (
                session.get("language_topic")
            )

            return result

        return perform(action)

    @app.post("/api/conversation/chat")
    @authenticated
    def conversation_chat():

        return communication()

    # Upgrade both existing communication interfaces.

    for url in (
        "/api/communicate",
        "/api/language/chat"
    ):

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

        app.view_functions[
            matches[0].endpoint
        ] = authenticated(communication)
