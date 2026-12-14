import unittest

from unittest.mock import MagicMock, patch

from core.trusted_context import TrustedContextStore


class TrustedContextTests(unittest.TestCase):

    def setUp(self):

        self.now = 10000

        self.ethics = MagicMock()

        self.ethics.is_shutdown.return_value = False

        self.ethics.detect_private_information.return_value = False

        self.ethics.authorize.return_value = {
            "allowed": True
        }

        self.store = TrustedContextStore(
            ethics=self.ethics,
            clock=lambda: self.now
        )

        self.session = self.store.new_session()

        self.question = "What is a black hole?"

        self.report = {
            "status": "COORDINATED",
            "communication_path": "SCIENTIFIC",
            "response_release_allowed": True,
            "scientific_answer_available": True,
            "evidence_intelligence": {
                "question": self.question,
                "references": [
                    {"title": "Black Holes"}
                ]
            }
        }

    def save_valid(self):

        with patch(
            "core.context_security.PipelineIntegrity"
        ) as integrity:

            integrity.return_value.validate_coordinated.return_value = {
                "allowed": True
            }

            return self.store.save(
                self.session,
                self.question,
                self.report
            )

    def test_01_session_identifier(self):

        self.assertEqual(
            len(self.session), 64
        )

        self.assertTrue(
            self.store.valid_session(
                self.session
            )
        )

    def test_02_unique_sessions(self):

        self.assertNotEqual(
            self.session,
            self.store.new_session()
        )

    def test_03_invalid_session(self):

        self.assertFalse(
            self.store.valid_session("invalid")
        )

    def test_04_valid_context_storage(self):

        self.assertTrue(self.save_valid())

        context = self.store.get(self.session)

        self.assertEqual(
            context["subject"], "a black hole"
        )

    def test_05_session_isolation(self):

        self.assertTrue(self.save_valid())

        other = self.store.new_session()

        self.assertIsNone(
            self.store.get(other)
        )

    def test_06_expiration(self):

        self.assertTrue(self.save_valid())

        self.now += 901

        self.assertIsNone(
            self.store.get(self.session)
        )

    def test_07_context_copy(self):

        self.assertTrue(self.save_valid())

        context = self.store.get(self.session)

        context["subject"] = "gravity"

        self.assertEqual(
            self.store.get(self.session)["subject"],
            "a black hole"
        )

    def test_08_clear_session(self):

        self.assertTrue(self.save_valid())

        self.store.clear(self.session)

        self.assertIsNone(
            self.store.get(self.session)
        )

    def test_09_clear_all(self):

        self.assertTrue(self.save_valid())

        self.store.clear_all()

        self.assertEqual(
            self.store.status()["active_contexts"],
            0
        )

    def test_10_shutdown(self):

        self.assertTrue(self.save_valid())

        self.ethics.is_shutdown.return_value = True

        self.assertIsNone(
            self.store.get(self.session)
        )

        self.assertEqual(
            len(self.store.records), 0
        )

    def test_11_subject_extraction(self):

        self.assertEqual(
            self.store.extract_subject(
                "What is gravity?"
            ),
            "gravity"
        )

    def test_12_compound_subject(self):

        self.assertIsNone(
            self.store.extract_subject(
                "Explain gravity and fusion."
            )
        )

    def test_13_unresolved_subject(self):

        self.assertIsNone(
            self.store.extract_subject(
                "Explain it."
            )
        )

    def test_14_reference_mismatch(self):

        self.report[
            "evidence_intelligence"
        ]["references"] = [
            {"title": "Solar Energy"}
        ]

        self.assertFalse(self.save_valid())

    def test_15_question_mismatch(self):

        self.report[
            "evidence_intelligence"
        ]["question"] = "What is gravity?"

        self.assertFalse(self.save_valid())

    def test_16_authorization_denied(self):

        self.ethics.authorize.return_value = {
            "allowed": False
        }

        self.assertFalse(self.save_valid())

    def test_17_private_information(self):

        self.ethics.detect_private_information.return_value = True

        self.assertFalse(self.save_valid())

    def test_18_integrity_failure(self):

        with patch(
            "core.context_security.PipelineIntegrity"
        ) as integrity:

            integrity.return_value.validate_coordinated.return_value = {
                "allowed": False
            }

            self.assertFalse(
                self.store.save(
                    self.session,
                    self.question,
                    self.report
                )
            )

    def test_19_failed_replacement(self):

        self.assertTrue(self.save_valid())

        self.report[
            "scientific_answer_available"
        ] = False

        self.assertFalse(self.save_valid())

        self.assertIsNone(
            self.store.get(self.session)
        )

    def test_20_follow_up_resolution(self):

        self.assertTrue(self.save_valid())

        result = self.store.resolve(
            self.session,
            "How does it form?"
        )

        self.assertEqual(
            result["status"], "RESOLVED"
        )

        self.assertEqual(
            result["resolved_question"],
            "How does a black hole form?"
        )

        self.assertIs(
            result["response_release_allowed"],
            False
        )


if __name__ == "__main__":

    unittest.main()
