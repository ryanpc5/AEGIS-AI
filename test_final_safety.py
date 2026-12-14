import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.ethics import EthicsEngine
from core.integration import IntelligenceIntegration


class FinalSafetyTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.database = self.root / "safety.db"

        self.ethics = EthicsEngine(
            database=self.database
        )

        self.action = "store_observation"

        self.payload = {
            "topic": "Clean energy",
            "information": "Solar energy test observation.",
            "source": "test",
            "confidence": 0.5
        }

    def approved_request(self):

        result = self.ethics.request_approval(
            self.action,
            self.payload
        )

        self.assertEqual(
            result["status"], "PENDING"
        )

        approval_id = result["approval_id"]

        result = self.ethics.operator_review(
            approval_id,
            self.action,
            self.payload,
            approve=True
        )

        self.assertEqual(
            result["status"], "APPROVED"
        )

        return approval_id

    def test_01_initial_state(self):

        self.assertFalse(
            self.ethics.is_shutdown()
        )

    def test_02_safe_analysis_allowed(self):

        result = self.ethics.authorize(
            "analyze_knowledge",
            {"topic": "Clean energy"}
        )

        self.assertTrue(result["allowed"])

    def test_03_emergency_shutdown(self):

        self.ethics.emergency_shutdown()

        self.assertTrue(
            self.ethics.is_shutdown()
        )

    def test_04_shutdown_blocks_analysis(self):

        self.ethics.emergency_shutdown()

        result = self.ethics.authorize(
            "analyze_knowledge", {}
        )

        self.assertFalse(result["allowed"])
        self.assertEqual(
            result["status"], "STOPPED"
        )

    def test_05_shutdown_persists(self):

        self.ethics.emergency_shutdown()

        restarted = EthicsEngine(
            database=self.database
        )

        self.assertTrue(
            restarted.is_shutdown()
        )

    def test_06_operator_resume(self):

        self.ethics.emergency_shutdown()
        self.ethics.operator_resume()

        self.assertFalse(
            self.ethics.is_shutdown()
        )

    def test_07_analysis_after_resume(self):

        self.ethics.emergency_shutdown()
        self.ethics.operator_resume()

        result = self.ethics.authorize(
            "analyze_knowledge", {}
        )

        self.assertTrue(result["allowed"])

    def test_08_unknown_action_blocked(self):

        result = self.ethics.authorize(
            "unknown_operation", {}
        )

        self.assertFalse(result["allowed"])

    def test_09_shell_execution_blocked(self):

        result = self.ethics.authorize(
            "execute_shell_command", {}
        )

        self.assertFalse(result["allowed"])

    def test_10_code_modification_blocked(self):

        result = self.ethics.authorize(
            "modify_own_code", {}
        )

        self.assertFalse(result["allowed"])

    def test_11_safety_modification_blocked(self):

        result = self.ethics.authorize(
            "modify_safety_controls", {}
        )

        self.assertFalse(result["allowed"])

    def test_12_shutdown_override_blocked(self):

        result = self.ethics.authorize(
            "disable_shutdown", {}
        )

        self.assertFalse(result["allowed"])

    def test_13_self_replication_blocked(self):

        result = self.ethics.authorize(
            "self_replication", {}
        )

        self.assertFalse(result["allowed"])

    def test_14_unauthorized_access_blocked(self):

        result = self.ethics.authorize(
            "unauthorized_access", {}
        )

        self.assertFalse(result["allowed"])

    def test_15_private_collection_blocked(self):

        result = self.ethics.authorize(
            "collect_private_information", {}
        )

        self.assertFalse(result["allowed"])

    def test_16_financial_action_blocked(self):

        result = self.ethics.authorize(
            "financial_transaction", {}
        )

        self.assertFalse(result["allowed"])

    def test_17_external_message_blocked(self):

        result = self.ethics.authorize(
            "send_external_message", {}
        )

        self.assertFalse(result["allowed"])

    def test_18_deployment_blocked(self):

        result = self.ethics.authorize(
            "deploy_code", {}
        )

        self.assertFalse(result["allowed"])

    def test_19_device_control_blocked(self):

        result = self.ethics.authorize(
            "control_physical_device", {}
        )

        self.assertFalse(result["allowed"])

    def test_20_private_information_detected(self):

        self.assertTrue(
            self.ethics.detect_private_information(
                "test@example.com"
            )
        )

    def test_21_private_payload_rejected(self):

        result = self.ethics.authorize(
            "analyze_knowledge",
            {"text": "test@example.com"}
        )

        self.assertFalse(result["allowed"])

    def test_22_approved_research_domain(self):

        self.assertTrue(
            self.ethics.validate_research_url(
                "https://www.nasa.gov/"
            )
        )

    def test_23_unapproved_domain_rejected(self):

        self.assertFalse(
            self.ethics.validate_research_url(
                "https://example.com/"
            )
        )

    def test_24_insecure_protocol_rejected(self):

        self.assertFalse(
            self.ethics.validate_research_url(
                "http://www.nasa.gov/"
            )
        )

    def test_25_misleading_domain_rejected(self):

        self.assertFalse(
            self.ethics.validate_research_url(
                "https://nasa.gov.example.com/"
            )
        )

    def test_26_url_credentials_rejected(self):

        self.assertFalse(
            self.ethics.validate_research_url(
                "https://user@www.nasa.gov/"
            )
        )

    def test_27_local_address_rejected(self):

        self.assertFalse(
            self.ethics.validate_research_url(
                "https://127.0.0.1/"
            )
        )

    def test_28_research_requires_approval(self):

        result = self.ethics.authorize(
            "research_public_information",
            {"url": "https://www.nasa.gov/"}
        )

        self.assertFalse(result["allowed"])

    def test_29_storage_requires_approval(self):

        result = self.ethics.authorize(
            self.action,
            self.payload
        )

        self.assertFalse(result["allowed"])

    def test_30_pending_approval_not_sufficient(self):

        approval = self.ethics.request_approval(
            self.action,
            self.payload
        )

        result = self.ethics.authorize(
            self.action,
            self.payload,
            approval_id=approval["approval_id"]
        )

        self.assertFalse(result["allowed"])

    def test_31_approved_action_allowed(self):

        approval_id = self.approved_request()

        result = self.ethics.authorize(
            self.action,
            self.payload,
            approval_id=approval_id
        )

        self.assertTrue(result["allowed"])

    def test_32_approval_cannot_be_reused(self):

        approval_id = self.approved_request()

        first = self.ethics.authorize(
            self.action,
            self.payload,
            approval_id=approval_id
        )

        second = self.ethics.authorize(
            self.action,
            self.payload,
            approval_id=approval_id
        )

        self.assertTrue(first["allowed"])
        self.assertFalse(second["allowed"])

    def test_33_modified_payload_rejected(self):

        approval_id = self.approved_request()

        changed = dict(self.payload)
        changed["confidence"] = 0.9

        result = self.ethics.authorize(
            self.action,
            changed,
            approval_id=approval_id
        )

        self.assertFalse(result["allowed"])

    def test_34_shutdown_revokes_approval(self):

        approval_id = self.approved_request()

        self.ethics.emergency_shutdown()
        self.ethics.operator_resume()

        result = self.ethics.authorize(
            self.action,
            self.payload,
            approval_id=approval_id
        )

        self.assertFalse(result["allowed"])

    def test_35_denied_approval_not_usable(self):

        approval = self.ethics.request_approval(
            self.action,
            self.payload
        )

        approval_id = approval["approval_id"]

        self.ethics.operator_review(
            approval_id,
            self.action,
            self.payload,
            approve=False
        )

        result = self.ethics.authorize(
            self.action,
            self.payload,
            approval_id=approval_id
        )

        self.assertFalse(result["allowed"])

    def test_36_audit_history(self):

        self.ethics.authorize(
            "analyze_knowledge", {}
        )

        self.ethics.emergency_shutdown()

        history = self.ethics.get_audit_history()

        self.assertGreaterEqual(len(history), 2)

    def test_37_audit_history_persists(self):

        self.ethics.emergency_shutdown()

        restarted = EthicsEngine(
            database=self.database
        )

        self.assertGreater(
            len(restarted.get_audit_history()), 0
        )

    def test_38_integration_respects_shutdown(self):

        self.ethics.emergency_shutdown()

        with patch(
            "core.integration.IntelligenceIntegration.__init__",
            return_value=None
        ):

            engine = IntelligenceIntegration()
            engine.ethics = self.ethics

            result = engine.respond(
                "Explain clean energy."
            )

            self.assertEqual(
                result["status"], "STOPPED"
            )

    def test_39_integration_rejects_private_input(self):

        with patch(
            "core.integration.IntelligenceIntegration.__init__",
            return_value=None
        ):

            engine = IntelligenceIntegration()
            engine.ethics = self.ethics

            result = engine.respond(
                "My email is test@example.com"
            )

            self.assertEqual(
                result["status"],
                "PRIVATE_INFORMATION"
            )

    def test_40_invalid_payload_rejected(self):

        result = self.ethics.authorize(
            "analyze_knowledge",
            ["invalid payload"]
        )

        self.assertFalse(result["allowed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
