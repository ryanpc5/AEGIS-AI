from functools import wraps

from flask import (
    jsonify,
    render_template,
    request,
    session,
    make_response
)

from core.knowledge_graph import (
    KnowledgeGraph,
    RELATIONS
)


def register_graph_routes(
    app,
    authenticated,
    operation_lock
):

    def payload():

        data = request.get_json(silent=True)

        return (
            data
            if isinstance(data, dict)
            else {}
        )

    def perform(action, allow_stopped=False):

        if not operation_lock.acquire(
            blocking=False
        ):

            return jsonify({
                "status": "BUSY"
            }), 409

        try:

            graph = KnowledgeGraph()

            if (
                graph.ethics.is_shutdown()
                and not allow_stopped
            ):

                return jsonify({
                    "status": "STOPPED"
                }), 409

            return jsonify(action(graph))

        except ValueError as error:

            return jsonify({
                "status": "INVALID_REQUEST",
                "message": str(error)
            }), 400

        except Exception:

            app.logger.exception(
                "Knowledge graph operation failed"
            )

            return jsonify({
                "status": "ERROR",
                "message": "Check server terminal."
            }), 500

        finally:

            operation_lock.release()

    @app.get("/graph")
    @authenticated
    def graph_page():

        return render_template(
            "graph.html",
            csrf=session["csrf"],
            relations=RELATIONS
        )

    @app.get("/api/graph/status")
    @authenticated
    def graph_status():

        return perform(
            lambda graph: graph.status(),
            allow_stopped=True
        )

    @app.get("/api/graph/data")
    @authenticated
    def graph_data():

        query = request.args.get(
            "q", ""
        ).strip()

        return perform(
            lambda graph: graph.graph_data(
                query or None
            )
        )

    @app.post("/api/graph/add")
    @authenticated
    def graph_add():

        data = payload()

        if data.get("confirm") is not True:

            return jsonify({
                "status": "CONFIRMATION_REQUIRED"
            }), 400

        return perform(
            lambda graph: graph.add_relationship(
                data.get("subject"),
                data.get("relation"),
                data.get("object"),
                data.get("source", "operator reviewed"),
                data.get("confidence", 0.5),
                data.get("negative", False),
                operator_enabled=True
            )
        )

    @app.post("/api/graph/search")
    @authenticated
    def graph_search():

        query = payload().get("query")

        return perform(
            lambda graph: {
                "relationships": graph.search(query)
            }
        )

    @app.post("/api/graph/neighbors")
    @authenticated
    def graph_neighbors():

        concept = payload().get("concept")

        return perform(
            lambda graph: {
                "relationships": graph.neighbors(
                    concept
                )
            }
        )

    @app.post("/api/graph/path")
    @authenticated
    def graph_path():

        data = payload()

        return perform(
            lambda graph: graph.find_path(
                data.get("start"),
                data.get("destination")
            )
        )

    @app.get("/api/graph/inferences")
    @authenticated
    def graph_inferences():

        return perform(
            lambda graph: {
                "inferences": graph.infer(),
                "stored_automatically": False
            }
        )

    @app.get("/api/graph/hypotheses")
    @authenticated
    def graph_hypotheses():

        return perform(
            lambda graph: {
                "hypotheses":
                    graph.discover_relationships(),
                "stored_automatically": False
            }
        )

    @app.get("/api/graph/contradictions")
    @authenticated
    def graph_contradictions():

        return perform(
            lambda graph: {
                "contradictions":
                    graph.contradictions()
            }
        )

    @app.post("/api/graph/delete")
    @authenticated
    def graph_delete():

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
            lambda graph: graph.delete_relationship(
                data["id"],
                operator_enabled=True
            ),
            allow_stopped=True
        )

    def enhance_communication(original):

        @wraps(original)
        def enhanced(*args, **kwargs):

            response = make_response(
                original(*args, **kwargs)
            )

            if response.status_code != 200:
                return response

            result = response.get_json(silent=True)

            if not isinstance(result, dict):
                return response

            if result.get("status") != "RESPONDED":
                return response

            if not isinstance(
                result.get("response"), str
            ):
                return response

            if result.get("intent") in {
                "greeting",
                "identity",
                "mission",
                "farewell",
                "system_status"
            }:
                return response

            message = payload().get("message", "")

            if not isinstance(message, str):
                return response

            if not operation_lock.acquire(
                blocking=False
            ):
                return response

            try:

                graph = KnowledgeGraph()

                if graph.ethics.is_shutdown():

                    return jsonify({
                        "status": "STOPPED"
                    }), 409

                if graph.ethics.detect_private_information(
                    message
                ):
                    return response

                query = message[:100]

                matches = graph.search(
                    query,
                    limit=20
                )

                disputed = {
                    graph.claim_key(item)
                    for item in graph.contradictions()
                }

                matches = [
                    edge for edge in matches
                    if not edge["negative"]
                    and graph.claim_key(edge)
                    not in disputed
                ][:3]

                if matches:

                    result["response"] += (
                        "\n\nRelated stored graph claims:"
                    )

                    for edge in matches:

                        result["response"] += (
                            "\n- "
                            + edge["subject"]
                            + " "
                            + edge["relation"].replace(
                                "_", " "
                            )
                            + " "
                            + edge["object"]
                            + " [Source: "
                            + edge["source"]
                            + "]"
                        )

                    result["response"] += (
                        "\nThese are reviewed stored "
                        "claims, not independently "
                        "verified facts."
                    )

                if graph.ethics.is_shutdown():

                    return jsonify({
                        "status": "STOPPED"
                    }), 409

                result["graph_knowledge_used"] = bool(
                    matches
                )

                result["graph_relationships"] = matches

                return jsonify(result)

            except Exception:

                app.logger.exception(
                    "Graph retrieval failed"
                )

                return response

            finally:

                operation_lock.release()

        return enhanced

    for url in (
        "/api/communicate",
        "/api/language/chat",
        "/api/conversation/chat"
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

        endpoint = matches[0].endpoint

        app.view_functions[endpoint] = (
            enhance_communication(
                app.view_functions[endpoint]
            )
        )
