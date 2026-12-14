import os
import json
import time
import secrets
import threading
import hmac

from pathlib import Path
from functools import wraps
from datetime import timedelta
from collections import deque

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for
)

from config import (
    NAME,
    MISSION,
    RESEARCH_TOPICS
)

from core.autonomy import AutonomyEngine


# ==========================================
# MODULE 1: APPLICATION CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

PASSWORD = os.environ.get("AEGIS_PASSWORD", "")
SECRET_KEY = os.environ.get("AEGIS_SECRET_KEY", "")

if len(PASSWORD) < 16:
    raise RuntimeError(
        "Set AEGIS_PASSWORD to at least 16 characters."
    )

if len(SECRET_KEY) < 32:
    raise RuntimeError(
        "Set AEGIS_SECRET_KEY before starting."
    )

app = Flask(__name__)

app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Strict",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    MAX_CONTENT_LENGTH=16384
)

aegis = AutonomyEngine()

operation_lock = threading.Lock()
state_lock = threading.RLock()
login_lock = threading.Lock()

failed_logins = deque()

runtime = {
    "running": False,
    "last_result": None,
    "last_error": None
}

research_candidates = {}

SOURCE_FILES = {
    "Memory": "core/memory.py",
    "Reasoning": "core/reasoning.py",
    "Learning": "core/learning.py",
    "Ethics": "core/ethics.py",
    "Research": "core/research.py",
    "Autonomy": "core/autonomy.py",
    "Controller": "core/controller.py",
    "Configuration": "config.py",
    "Website": "app.py"
}


# ==========================================
# MODULE 2: SECURITY AND AUTHENTICATION
# ==========================================

@app.after_request
def security_headers(response):

    response.headers["Cache-Control"] = "no-store"

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = (
        "no-referrer"
    )

    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "object-src 'none'; "
        "base-uri 'none'; "
        "form-action 'self'"
    )

    return response


def authenticated(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if session.get("authenticated") is not True:

            if request.path.startswith("/api/"):
                return jsonify({
                    "error": "Authentication required"
                }), 401

            return redirect(url_for("login"))

        if request.method != "GET":

            token = request.headers.get(
                "X-CSRF-Token", ""
            )

            expected = session.get("csrf", "")

            if (
                not expected
                or not hmac.compare_digest(
                    token, expected
                )
            ):
                return jsonify({
                    "error": "Invalid security token"
                }), 403

        return function(*args, **kwargs)

    return wrapper


def payload():

    data = request.get_json(silent=True)

    return data if isinstance(data, dict) else {}


def valid_topic(topic):

    return (
        isinstance(topic, str)
        and topic in RESEARCH_TOPICS
    )


def error(message, status=400):

    return jsonify({
        "error": message
    }), status


@app.route("/login", methods=["GET", "POST"])
def login():

    message = ""

    if request.method == "GET":

        session["login_csrf"] = (
            secrets.token_urlsafe(32)
        )

    if request.method == "POST":

        token = request.form.get("csrf", "")
        expected = session.get("login_csrf", "")

        if (
            not expected
            or not hmac.compare_digest(
                token, expected
            )
        ):
            return "Invalid login token", 403

        now = time.monotonic()

        with login_lock:

            while (
                failed_logins
                and now - failed_logins[0] > 300
            ):
                failed_logins.popleft()

            if len(failed_logins) >= 5:

                return render_template(
                    "login.html",
                    message="Wait five minutes.",
                    csrf=expected
                ), 429

            supplied = request.form.get(
                "password", ""
            )

            if hmac.compare_digest(
                supplied.encode("utf-8"),
                PASSWORD.encode("utf-8")
            ):

                failed_logins.clear()

                session.clear()
                session.permanent = True
                session["authenticated"] = True
                session["csrf"] = (
                    secrets.token_urlsafe(32)
                )

                return redirect(url_for("dashboard"))

            failed_logins.append(now)

        message = "Incorrect operator password."

    return render_template(
        "login.html",
        message=message,
        csrf=session["login_csrf"]
    )


@app.post("/api/logout")
@authenticated
def logout():

    session.clear()

    return jsonify({"status": "LOGGED_OUT"})


@app.get("/")
@authenticated
def dashboard():

    return render_template(
        "index.html",
        name=NAME,
        mission=MISSION,
        csrf=session["csrf"],
        topics=RESEARCH_TOPICS
    )


# ==========================================
# MODULE 3: LIVE SYSTEM STATUS
# ==========================================

@app.get("/api/status")
@authenticated
def status():

    report = aegis.system_status()

    with state_lock:
        report["runtime"] = dict(runtime)

    return jsonify(report)


@app.get("/api/activity")
@authenticated
def activity():

    return jsonify(
        aegis.get_activity_history(50)
    )


# ==========================================
# MODULE 4: COMMUNICATION AND REASONING
# ==========================================

@app.post("/api/communicate")
@authenticated
def communicate():

    message = payload().get("message", "")

    if not isinstance(message, str):
        return error("Invalid message")

    message = message.strip()

    if not message or len(message) > 500:
        return error("Enter 1 to 500 characters.")

    if aegis.ethics.detect_private_information(
        message
    ):
        return error(
            "Possible private information detected."
        )

    if not operation_lock.acquire(blocking=False):
        return error("AEGIS is busy.", 409)

    try:

        if aegis.ethics.is_shutdown():
            return error("Emergency shutdown active.", 423)

        lower = message.lower()

        topic = next(
            (
                item for item in RESEARCH_TOPICS
                if item.lower() in lower
            ),
            None
        )

        if topic is None:

            return jsonify({
                "response": (
                    "I currently use symbolic reasoning. "
                    "Please ask me to analyze one of my "
                    "supported mission topics."
                ),
                "supported_topics": RESEARCH_TOPICS
            })

        report = aegis.controller.think(topic)

        if (
            report.get("allowed") is False
            or report.get("status") == "STOPPED"
        ):
            return jsonify(report)

        observations = report.get(
            "observations", 0
        )

        conclusions = report.get(
            "conclusions", []
        )

        response = (
            f"Analysis of {topic} completed. "
            f"I have {observations} observations "
            f"under this topic and generated "
            f"{len(conclusions)} logical conclusions. "
            "My conclusions depend on the quality "
            "and structure of my stored knowledge."
        )

        return jsonify({
            "response": response,
            "topic": topic,
            "reasoning": report
        })

    finally:
        operation_lock.release()


# ==========================================
# MODULE 5: KNOWLEDGE EXPLORER
# ==========================================

@app.get("/api/memory")
@authenticated
def memory():

    query = request.args.get(
        "q", ""
    ).lower()[:200]

    entries = aegis.memory.load()

    matches = [
        item for item in entries
        if not query
        or query in item.get("topic", "").lower()
        or query in item.get(
            "information", ""
        ).lower()
    ]

    return jsonify({
        "total": len(entries),
        "matches": len(matches),
        "entries": matches[-200:][::-1]
    })


# ==========================================
# MODULE 6: LEARNING ANALYTICS
# ==========================================

@app.get("/api/learning")
@authenticated
def learning():

    history = aegis.learning.load_history()

    return jsonify({
        "performance":
            aegis.learning.evaluate_performance(),
        "trend":
            aegis.learning.learning_trend(),
        "strategy":
            aegis.learning.adapt_strategy(),
        "priorities":
            aegis.learning.prioritize_research(),
        "history": history[-100:]
    })


# ==========================================
# MODULE 7: READ-ONLY SOURCE CODE
# ==========================================

@app.get("/api/source")
@authenticated
def source_list():

    return jsonify(list(SOURCE_FILES.keys()))


@app.get("/api/source/<module>")
@authenticated
def source_code(module):

    if module not in SOURCE_FILES:
        return error("Unknown module", 404)

    path = (
        BASE_DIR / SOURCE_FILES[module]
    ).resolve()

    if (
        not path.is_relative_to(BASE_DIR)
        or not path.is_file()
    ):
        return error("Source unavailable", 404)

    if path.stat().st_size > 500000:
        return error("Source file too large")

    code = path.read_text(encoding="utf-8")

    return jsonify({
        "module": module,
        "file": SOURCE_FILES[module],
        "lines": len(code.splitlines()),
        "code": code,
        "read_only": True
    })


# ==========================================
# MODULE 8: AUTONOMOUS INTELLIGENCE
# ==========================================

def intelligence_worker(cycles):

    try:

        result = aegis.run_session(
            cycles=cycles,
            operator_enabled=True
        )

        with state_lock:
            runtime["last_result"] = result

    except Exception as exc:

        with state_lock:
            runtime["last_error"] = (
                type(exc).__name__
            )

    finally:

        with state_lock:
            runtime["running"] = False

        operation_lock.release()


@app.post("/api/autonomy/start")
@authenticated
def start_autonomy():

    data = payload()

    cycles = data.get("cycles", 1)

    if data.get("confirm") is not True:
        return error("Operator confirmation required")

    if type(cycles) is not int or not 1 <= cycles <= 5:
        return error("Select 1 to 5 cycles")

    if not operation_lock.acquire(blocking=False):
        return error("AEGIS is busy.", 409)

    if aegis.ethics.is_shutdown():

        operation_lock.release()

        return error("Emergency shutdown active.", 423)

    with state_lock:

        runtime["running"] = True
        runtime["last_result"] = None
        runtime["last_error"] = None

    worker = threading.Thread(
        target=intelligence_worker,
        args=(cycles,),
        daemon=True
    )

    try:
        worker.start()

    except Exception:

        with state_lock:
            runtime["running"] = False

        operation_lock.release()

        return error("Unable to start session", 500)

    return jsonify({
        "status": "STARTED",
        "cycles": cycles
    })


# ==========================================
# MODULE 9: HUMAN-APPROVED RESEARCH
# ==========================================

@app.post("/api/research/plan")
@authenticated
def research_plan():

    topic = payload().get("topic")

    if not valid_topic(topic):
        return error("Invalid research topic")

    if not operation_lock.acquire(blocking=False):
        return error("AEGIS is busy.", 409)

    try:
        return jsonify(
            aegis.create_research_plan(topic)
        )

    finally:
        operation_lock.release()


@app.post("/api/research/fetch")
@authenticated
def research_fetch():

    data = payload()

    topic = data.get("topic")
    url = data.get("url")

    if data.get("confirm") is not True:
        return error("Human approval required")

    if not valid_topic(topic):
        return error("Invalid topic")

    if not isinstance(url, str):
        return error("Invalid URL")

    if not operation_lock.acquire(blocking=False):
        return error("AEGIS is busy.", 409)

    try:

        if aegis.ethics.is_shutdown():
            return error("Shutdown active", 423)

        plan = aegis.create_research_plan(topic)

        if url not in plan.get(
            "candidate_urls", []
        ):
            return error("URL not in research plan")

        approval = aegis.request_research_approval(
            topic, url
        )

        if approval.get("status") != "PENDING":
            return jsonify(approval)

        approval_id = approval["approval_id"]

        review = aegis.ethics.operator_review(
            approval_id,
            "research_public_information",
            {"url": url},
            approve=True
        )

        if review.get("status") != "APPROVED":
            return jsonify(review)

        report = aegis.execute_approved_research(
            topic,
            url,
            approval_id
        )

        candidates = []

        with state_lock:

            research_candidates.clear()

            for candidate in report.get(
                "candidates", []
            ):

                candidate_id = (
                    secrets.token_urlsafe(24)
                )

                research_candidates[candidate_id] = {
                    "candidate": candidate,
                    "expires": time.monotonic() + 1800
                }

                candidates.append({
                    "id": candidate_id,
                    "topic": candidate["topic"],
                    "information":
                        candidate["information"],
                    "source": candidate["source"],
                    "confidence":
                        candidate["confidence"],
                    "verified": False
                })

        return jsonify({
            "status": report.get("status"),
            "observations_found": len(candidates),
            "candidates": candidates
        })

    finally:
        operation_lock.release()


@app.post("/api/research/review")
@authenticated
def review_observation():

    data = payload()

    candidate_id = data.get("id")
    approve = data.get("approve")

    if (
        not isinstance(candidate_id, str)
        or type(approve) is not bool
    ):
        return error("Invalid review")

    if not operation_lock.acquire(blocking=False):
        return error("AEGIS is busy.", 409)

    try:

        if aegis.ethics.is_shutdown():
            return error("Shutdown active", 423)

        with state_lock:

            record = research_candidates.pop(
                candidate_id, None
            )

        if (
            not record
            or time.monotonic() > record["expires"]
        ):
            return error("Candidate expired", 404)

        if not approve:

            return jsonify({
                "status": "REJECTED"
            })

        candidate = record["candidate"]

        approval = aegis.research.request_storage(
            candidate
        )

        if approval.get("status") != "PENDING":
            return jsonify(approval)

        approval_id = approval["approval_id"]

        review = aegis.ethics.operator_review(
            approval_id,
            "store_observation",
            aegis.research.observation_payload(
                candidate
            ),
            approve=True
        )

        if review.get("status") != "APPROVED":
            return jsonify(review)

        result = aegis.research.store_observation(
            candidate,
            approval_id
        )

        return jsonify(result)

    finally:
        operation_lock.release()


# ==========================================
# MODULE 10: EMERGENCY SHUTDOWN
# ==========================================

@app.post("/api/shutdown")
@authenticated
def shutdown():

    result = aegis.emergency_shutdown()

    with state_lock:
        research_candidates.clear()

    return jsonify(result)


@app.post("/api/resume")
@authenticated
def resume():

    data = payload()

    if data.get("confirm") is not True:
        return error("Operator confirmation required")

    if not operation_lock.acquire(blocking=False):
        return error(
            "Wait for the current operation to finish.",
            409
        )

    try:

        result = aegis.ethics.operator_resume()

        aegis.stop_event.clear()

        return jsonify(result)

    finally:
        operation_lock.release()


# ==========================================
# MODULE 11: START PRIVATE WEBSITE
# ==========================================


# Neural Intelligence Dashboard
from core.neural_web import register_neural_routes

register_neural_routes(
    app,
    authenticated,
    operation_lock,
    aegis
)


from core.hybrid_web import register_hybrid_routes

register_hybrid_routes(
    app,
    authenticated,
    operation_lock,
    aegis
)


from core.language_web import register_language_routes

register_language_routes(
    app,
    authenticated,
    operation_lock,
    aegis
)


from core.conversation_web import register_conversation_routes

register_conversation_routes(
    app,
    authenticated,
    operation_lock
)


from core.graph_web import register_graph_routes

register_graph_routes(
    app,
    authenticated,
    operation_lock
)


from core.problem_web import register_problem_routes

register_problem_routes(
    app,
    authenticated,
    operation_lock
)

from core.generative_web import register_generative_routes
register_generative_routes(app, authenticated, operation_lock)


from core.integration_web import register_integration_routes

register_integration_routes(
    app,
    authenticated,
    operation_lock
)


from core.evidence_web import register_evidence_routes

register_evidence_routes(
    app,
    authenticated,
    operation_lock
)



from core.evidence_gateway import register_evidence_gateway

register_evidence_gateway(
    app,
    operation_lock,
    routes=(
        "/api/communicate",
        "/api/language/chat",
        "/api/conversation/chat"
    )
)


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=8000,
        debug=False,
        use_reloader=False,
        threaded=True
    )
