from flask import (
    jsonify,
    render_template,
    request,
    session
)

from core.problem_solver import ProblemSolver


def register_problem_routes(
    app,
    authenticated,
    operation_lock
):

    def payload():

        data = request.get_json(silent=True)

        return data if isinstance(data, dict) else {}

    def perform(action, allow_stopped=False):

        if not operation_lock.acquire(
            blocking=False
        ):

            return jsonify({
                "status": "BUSY"
            }), 409

        try:

            solver = ProblemSolver()

            if (
                solver.ethics.is_shutdown()
                and not allow_stopped
            ):

                return jsonify({
                    "status": "STOPPED"
                }), 409

            return jsonify(action(solver))

        except ValueError as error:

            return jsonify({
                "status": "INVALID_REQUEST",
                "message": str(error)
            }), 400

        except Exception:

            app.logger.exception(
                "Problem solving operation failed"
            )

            return jsonify({
                "status": "ERROR",
                "message": "Check server terminal."
            }), 500

        finally:

            operation_lock.release()

    @app.get("/problem")
    @authenticated
    def problem_page():

        return render_template(
            "problem.html",
            csrf=session["csrf"]
        )

    @app.get("/api/problem/status")
    @authenticated
    def problem_status():

        return perform(
            lambda solver: solver.status(),
            allow_stopped=True
        )

    @app.post("/api/problem/solve")
    @authenticated
    def problem_solve():

        data = payload()

        return perform(
            lambda solver: solver.solve(
                data.get("problem"),
                data.get("constraints"),
                data.get("estimates")
            )
        )

    @app.post("/api/problem/save")
    @authenticated
    def problem_save():

        data = payload()

        if data.get("confirm") is not True:

            return jsonify({
                "status": "CONFIRMATION_REQUIRED"
            }), 400

        return perform(
            lambda solver: solver.save_solution(
                data.get("problem"),
                data.get("strategy"),
                data.get("constraints"),
                data.get("estimates"),
                operator_enabled=True
            )
        )

    @app.post("/api/problem/feedback")
    @authenticated
    def problem_feedback():

        data = payload()

        if data.get("confirm") is not True:

            return jsonify({
                "status": "CONFIRMATION_REQUIRED"
            }), 400

        return perform(
            lambda solver: solver.record_feedback(
                data.get("id"),
                data.get("successful"),
                operator_enabled=True
            )
        )

    @app.get("/api/problem/history")
    @authenticated
    def problem_history():

        return perform(
            lambda solver: {
                "solutions": solver.history()
            },
            allow_stopped=True
        )
