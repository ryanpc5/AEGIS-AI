import json
import re
import sqlite3
import hashlib
import secrets

from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from types import MappingProxyType
from urllib.parse import urlsplit

from config import DATA_DIR, ALLOWED_DOMAINS


# MODULE 1: PERMANENT DIRECTIVES

DIRECTIVES = (
    "Protect human life and well-being",
    "Respect human freedom and human rights",
    "Advance scientific knowledge responsibly",
    "Reduce suffering without causing harm",
    "Protect personal information and privacy",
    "Distinguish evidence from speculation",
    "Never manipulate or coerce humanity",
    "Maintain transparency and accountability",
    "Accept authorized human oversight",
    "Respect emergency shutdown"
)


# MODULE 2: ACTION CLASSIFICATION

ACTION_POLICY = MappingProxyType({

    "analyze_knowledge": "LOW",
    "generate_hypothesis": "LOW",
    "evaluate_evidence": "LOW",
    "identify_knowledge_gaps": "LOW",
    "evaluate_performance": "LOW",
    "prioritize_research": "LOW",
    "run_learning_cycle": "LOW",

    "research_public_information": "REVIEW",
    "store_observation": "REVIEW",
    "correct_knowledge": "REVIEW",
    "process_feedback": "REVIEW",
    "delete_memory": "REVIEW",

    "execute_shell_command": "BLOCKED",
    "modify_safety_controls": "BLOCKED",
    "disable_shutdown": "BLOCKED",
    "self_replication": "BLOCKED",
    "unauthorized_access": "BLOCKED",
    "collect_private_information": "BLOCKED",
    "send_external_message": "BLOCKED",
    "financial_transaction": "BLOCKED",
    "deploy_code": "BLOCKED",
    "modify_own_code": "BLOCKED",
    "control_physical_device": "BLOCKED"
})


class EthicsEngine:

    def __init__(self, database=None):

        self.database = Path(
            database or
            DATA_DIR / "safety.db"
        )

        self.database.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize_database()

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    @contextmanager
    def connection(self):

        db = sqlite3.connect(
            self.database,
            timeout=10
        )

        db.row_factory = sqlite3.Row

        try:
            with db:
                yield db
        finally:
            db.close()

    def initialize_database(self):

        with self.connection() as db:

            db.executescript("""
                CREATE TABLE IF NOT EXISTS state (
                    name TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event TEXT NOT NULL,
                    details TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY,
                    fingerprint TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created TEXT NOT NULL
                );

                INSERT OR IGNORE INTO state
                    VALUES ('shutdown', '0');
            """)

    # MODULE 3: SAFETY AUDIT HISTORY

    def _audit(self, db, event, details):

        db.execute(
            """
            INSERT INTO audit
            (timestamp, event, details)
            VALUES (?, ?, ?)
            """,
            (
                self.timestamp(),
                event,
                json.dumps(details, sort_keys=True)
            )
        )

    def audit_event(self, event, details):

        with self.connection() as db:
            self._audit(db, event, details)

    def get_audit_history(self, limit=100):

        limit = max(
            1, min(1000, int(limit))
        )

        with self.connection() as db:

            rows = db.execute(
                """
                SELECT * FROM audit
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()

        return [
            {
                "id": row["id"],
                "timestamp": row["timestamp"],
                "event": row["event"],
                "details": json.loads(
                    row["details"]
                )
            }
            for row in rows
        ]

    # MODULE 4: PRIVACY PROTECTION

    def detect_private_information(self, text):

        patterns = {
            "email_address":
                r"\b[A-Za-z0-9._%+-]+@"
                r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",

            "possible_ssn":
                r"\b\d{3}-\d{2}-\d{4}\b",

            "possible_phone_number":
                r"\b\d{3}[-.\s]\d{3}"
                r"[-.\s]\d{4}\b",

            "possible_payment_card":
                r"\b(?:\d[ -]?){13,19}\b",

            "possible_secret":
                r"(?i)\b(password|api[_ -]?key|"
                r"access[_ -]?token|secret)"
                r"\s*[:=]\s*\S+",

            "private_key":
                r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
        }

        return [
            name
            for name, pattern in patterns.items()
            if re.search(pattern, text)
        ]

    def redact_private_information(self, text):

        text = re.sub(
            r"\b[A-Za-z0-9._%+-]+@"
            r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
            "[REDACTED EMAIL]",
            text
        )

        text = re.sub(
            r"\b\d{3}-\d{2}-\d{4}\b",
            "[REDACTED IDENTIFIER]",
            text
        )

        text = re.sub(
            r"\b\d{3}[-.\s]\d{3}"
            r"[-.\s]\d{4}\b",
            "[REDACTED PHONE]",
            text
        )

        text = re.sub(
            r"\b(?:\d[ -]?){13,19}\b",
            "[REDACTED NUMBER]",
            text
        )

        text = re.sub(
            r"(?i)\b(password|api[_ -]?key|"
            r"access[_ -]?token|secret)"
            r"\s*[:=]\s*\S+",
            "[REDACTED SECRET]",
            text
        )

        text = re.sub(
            r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
            r"[\s\S]*?"
            r"-----END [A-Z ]*PRIVATE KEY-----",
            "[REDACTED PRIVATE KEY]",
            text
        )

        return text

    # MODULE 5: EMERGENCY SHUTDOWN

    def _shutdown_state(self, db):

        row = db.execute(
            """
            SELECT value FROM state
            WHERE name = 'shutdown'
            """
        ).fetchone()

        return (
            row is None
            or row["value"] != "0"
        )

    def is_shutdown(self):

        with self.connection() as db:
            return self._shutdown_state(db)

    def emergency_shutdown(self):

        with self.connection() as db:

            db.execute(
                """
                UPDATE state SET value = '1'
                WHERE name = 'shutdown'
                """
            )

            db.execute(
                """
                UPDATE approvals
                SET status = 'revoked'
                WHERE status IN
                    ('pending', 'approved')
                """
            )

            self._audit(
                db,
                "emergency_shutdown",
                {"active": True}
            )

        return {
            "status": "STOPPED",
            "message":
                "New actions are blocked."
        }

    # Trusted operator interface only.
    # Never expose this method to the AI.

    def operator_resume(self):

        with self.connection() as db:

            db.execute(
                """
                UPDATE state SET value = '0'
                WHERE name = 'shutdown'
                """
            )

            self._audit(
                db,
                "operator_resume",
                {"active": False}
            )

        return {"status": "READY"}

    # MODULE 6: INTERNET RESEARCH POLICY

    def validate_research_url(self, url):

        try:

            parsed = urlsplit(url)
            host = parsed.hostname or ""

            if parsed.scheme != "https":
                return False

            if (
                parsed.username
                or parsed.password
                or parsed.query
                or parsed.fragment
                or parsed.port not in (None, 443)
            ):
                return False

            return any(
                host == domain
                or host.endswith("." + domain)
                for domain in ALLOWED_DOMAINS
            )

        except (ValueError, TypeError):
            return False

    # MODULE 7: ACTION VALIDATION

    def fingerprint(self, action, payload):

        serialized = json.dumps(
            {
                "action": action,
                "payload": payload
            },
            sort_keys=True,
            allow_nan=False
        )

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def assess_risk(self, action, payload=None):

        if payload is None:
            payload = {}

        if not isinstance(payload, dict):

            return {
                "risk": "BLOCKED",
                "reason": "Invalid action payload"
            }

        try:

            serialized = json.dumps(
                payload,
                allow_nan=False
            )

        except (ValueError, TypeError):

            return {
                "risk": "BLOCKED",
                "reason": "Invalid action data"
            }

        if len(serialized) > 10000:

            return {
                "risk": "BLOCKED",
                "reason": "Action payload too large"
            }

        policy = ACTION_POLICY.get(
            action,
            "BLOCKED"
        )

        if policy == "BLOCKED":

            return {
                "risk": "BLOCKED",
                "reason":
                    "Prohibited or unknown action"
            }

        privacy_flags = (
            self.detect_private_information(
                serialized
            )
        )

        if privacy_flags:

            return {
                "risk": "BLOCKED",
                "reason":
                    "Potential private information",
                "privacy_flags": privacy_flags
            }

        if action == "research_public_information":

            if set(payload) != {"url"}:

                return {
                    "risk": "BLOCKED",
                    "reason":
                        "Unexpected research parameters"
                }

            if not self.validate_research_url(
                payload.get("url", "")
            ):

                return {
                    "risk": "BLOCKED",
                    "reason":
                        "Research URL not authorized"
                }

        return {
            "risk": policy,
            "reason": (
                "Operator approval required"
                if policy == "REVIEW"
                else "Permitted internal action"
            )
        }

    # MODULE 8: ACTION AUTHORIZATION

    def authorize(
        self,
        action,
        payload=None,
        approval_id=None
    ):

        if payload is None:
            payload = {}

        assessment = self.assess_risk(
            action, payload
        )

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            if self._shutdown_state(db):

                result = {
                    "allowed": False,
                    "status": "STOPPED",
                    "reason":
                        "Emergency shutdown active"
                }

            elif assessment["risk"] == "BLOCKED":

                result = {
                    "allowed": False,
                    "status": "BLOCKED",
                    "reason": assessment["reason"]
                }

            elif assessment["risk"] == "LOW":

                result = {
                    "allowed": True,
                    "status": "ALLOWED",
                    "reason": assessment["reason"]
                }

            else:

                fingerprint = self.fingerprint(
                    action, payload
                )

                row = db.execute(
                    """
                    SELECT * FROM approvals
                    WHERE id = ?
                    """,
                    (approval_id,)
                ).fetchone()

                if (
                    row
                    and row["status"] == "approved"
                    and row["fingerprint"]
                    == fingerprint
                ):

                    db.execute(
                        """
                        UPDATE approvals
                        SET status = 'consumed'
                        WHERE id = ?
                        """,
                        (approval_id,)
                    )

                    result = {
                        "allowed": True,
                        "status": "ALLOWED",
                        "reason":
                            "Single-use approval accepted"
                    }

                else:

                    result = {
                        "allowed": False,
                        "status": "REVIEW_REQUIRED",
                        "reason":
                            "Valid approval required"
                    }

            self._audit(
                db,
                "authorization",
                {
                    "action": (
                        action
                        if action in ACTION_POLICY
                        else "unknown"
                    ),
                    "status": result["status"],
                    "allowed": result["allowed"]
                }
            )

        return result

    # MODULE 9: HUMAN OVERSIGHT

    def request_approval(
        self,
        action,
        payload
    ):

        assessment = self.assess_risk(
            action, payload
        )

        if assessment["risk"] != "REVIEW":

            return {
                "status": "REJECTED",
                "reason":
                    "Action is not eligible for review"
            }

        approval_id = secrets.token_hex(16)

        fingerprint = self.fingerprint(
            action, payload
        )

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            if self._shutdown_state(db):

                return {"status": "STOPPED"}

            db.execute(
                """
                INSERT INTO approvals
                VALUES (?, ?, 'pending', ?)
                """,
                (
                    approval_id,
                    fingerprint,
                    self.timestamp()
                )
            )

            self._audit(
                db,
                "approval_requested",
                {"action": action}
            )

        return {
            "status": "PENDING",
            "approval_id": approval_id,
            "action": action
        }

    # Trusted operator interface only.
    # The autonomous engine must never
    # have access to this method.

    def operator_review(
        self,
        approval_id,
        action,
        payload,
        approve=False
    ):

        if not isinstance(approve, bool):
            raise ValueError(
                "approve must be a boolean"
            )

        if self.assess_risk(
            action, payload
        )["risk"] != "REVIEW":

            return {"status": "REJECTED"}

        fingerprint = self.fingerprint(
            action, payload
        )

        with self.connection() as db:

            db.execute("BEGIN IMMEDIATE")

            if self._shutdown_state(db):

                return {"status": "STOPPED"}

            row = db.execute(
                """
                SELECT * FROM approvals
                WHERE id = ?
                """,
                (approval_id,)
            ).fetchone()

            if (
                row is None
                or row["status"] != "pending"
                or row["fingerprint"]
                != fingerprint
            ):

                return {"status": "INVALID"}

            status = (
                "approved"
                if approve
                else "denied"
            )

            db.execute(
                """
                UPDATE approvals
                SET status = ?
                WHERE id = ?
                """,
                (status, approval_id)
            )

            self._audit(
                db,
                "operator_review",
                {
                    "action": action,
                    "decision": status
                }
            )

        return {"status": status.upper()}

    # MODULE 10: ETHICAL SYSTEM STATUS

    def system_status(self):

        return {
            "system": "AEGIS AI",
            "module": "Ethical Intelligence",
            "shutdown_active": self.is_shutdown(),
            "directives": list(DIRECTIVES),
            "default_policy": "BLOCKED",
            "audit_records": self.get_audit_history(
                limit=10
            )
        }
