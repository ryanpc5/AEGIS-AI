import os
import json
import sys
import time

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parent

CONFIG_FILE = BASE_DIR / "scheduled" / "configuration.json"
STATE_DIR = BASE_DIR / "scheduled_state"
HISTORY_FILE = STATE_DIR / "history.json"
REPORT_FILE = STATE_DIR / "latest_report.json"

STATE_DIR.mkdir(parents=True, exist_ok=True)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def save_json(path, data):
    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    os.replace(temporary, path)


def load_history():
    if not HISTORY_FILE.exists():
        return []

    history = json.loads(
        HISTORY_FILE.read_text(encoding="utf-8")
    )

    if not isinstance(history, list):
        raise ValueError("Invalid scheduled history")

    return history


def load_configuration():
    return json.loads(
        CONFIG_FILE.read_text(encoding="utf-8")
    )


def authorized(settings):
    return (
        settings.get("scheduled_operations_enabled") is True
        and os.getenv("AEGIS_SCHEDULED_ENABLED") == "true"
        and settings.get("human_oversight_required") is True
        and settings.get("automatic_internet_research") is False
        and settings.get("automatic_code_modification") is False
    )


def main():
    started = time.monotonic()

    print("=" * 60)
    print("AEGIS SCHEDULED INTELLIGENCE")
    print(timestamp())
    print("=" * 60)

    settings = load_configuration()

    if not authorized(settings):
        print("Scheduled operations are disabled.")
        return 0

    cycles = settings.get("cycles_per_activation")

    if type(cycles) is not int or cycles != 1:
        raise ValueError("Only one cycle is authorized")

    history = load_history()

    today = timestamp()[:10]

    daily_activations = sum(
        1 for item in history
        if item.get("timestamp", "").startswith(today)
    )

    daily_limit = min(
        4,
        int(settings["maximum_daily_activations"])
    )

    if daily_activations >= daily_limit:
        print("Daily activation limit reached.")
        return 0

    activation_id = str(uuid4())

    activation = {
        "id": activation_id,
        "timestamp": timestamp(),
        "status": "STARTED"
    }

    history.append(activation)
    save_json(HISTORY_FILE, history)

    try:
        from core.autonomy import AutonomyEngine

        aegis = AutonomyEngine()

        if aegis.ethics.is_shutdown():
            activation["status"] = "STOPPED"
            save_json(HISTORY_FILE, history)
            print("AEGIS safety shutdown is active.")
            return 0

        print("Evaluating mission objectives...")

        result = aegis.run_session(
            cycles=1,
            operator_enabled=True
        )

        elapsed = round(time.monotonic() - started, 2)

        report = {
            "system": "AEGIS AI",
            "activation_id": activation_id,
            "timestamp": timestamp(),
            "elapsed_seconds": elapsed,
            "result": result,
            "automatic_network_access": False,
            "human_review_required": True
        }

        save_json(REPORT_FILE, report)

        activation["status"] = result.get(
            "status", "UNKNOWN"
        )

        activation["completed_cycles"] = result.get(
            "completed_cycles", 0
        )

        activation["elapsed_seconds"] = elapsed

        save_json(HISTORY_FILE, history)

        print(json.dumps(report, indent=4))

        if result.get("completed_cycles", 0) != 1:
            print("No intelligence cycle completed.")
            return 1

        print("SCHEDULED INTELLIGENCE COMPLETED")
        return 0

    except Exception as error:
        activation["status"] = "FAILED"
        activation["error_type"] = type(error).__name__

        save_json(HISTORY_FILE, history)

        print("Scheduled operation failed:")
        print(type(error).__name__)

        return 1


if __name__ == "__main__":
    sys.exit(main())
