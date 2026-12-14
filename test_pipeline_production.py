import unittest

from copy import deepcopy
from unittest.mock import patch

from core.pipeline_integrity import PipelineIntegrity
from core.response_security import ResponseSecurity

import test_unified_routing as routing
import test_unified_api_security as api


class PipelineProductionTests(unittest.TestCase):

    def setUp(self):

        self.fixture = routing.UnifiedRoutingTests()

        self.addCleanup(self.fixture.doCleanups)

        self.fixture.setUp()

        self.security = ResponseSecurity()

    def valid_evidence(self):

        return deepcopy(
            self.fixture.evidence_fixture()
        )

    def coordinated(self):

        result = self.fixture.unified.integrate(
            "What is a black hole?",
            self.fixture.language_fixture()
        )

        self.assertEqual(
            result["status"], "COORDINATED"
        )

        return result

    def integrated(self):

        evidence = self.coordinated()

        return {
            "status": "INTEGRATED",
            "final_response": evidence["answer"],
            "language_response": evidence["answer"],
            "scientific_answer_available":
                evidence["scientific_answer_available"],
            "evidence_pipeline_used": True,
            "unified_evidence": evidence
        }

    def reject_at_coordinator(self, evidence):

        self.fixture.engine.answer.return_value = (
            evidence
        )

        result = self.fixture.unified.integrate(
            "What is a black hole?",
            self.fixture.language_fixture()
        )

        self.assertIs(
            result["response_release_allowed"],
            False
        )

        self.assertNotIn("answer", result)

    def test_01_valid_coordination(self):

        result = self.coordinated()

        self.assertIs(
            result["response_release_allowed"],
            True
        )

    def test_02_missing_pipeline(self):

        evidence = self.valid_evidence()
        del evidence["pipeline"]

        self.reject_at_coordinator(evidence)

    def test_03_empty_pipeline(self):

        evidence = self.valid_evidence()
        evidence["pipeline"] = []

        self.reject_at_coordinator(evidence)

    def test_04_reordered_pipeline(self):

        evidence = self.valid_evidence()
        evidence["pipeline"].reverse()

        self.reject_at_coordinator(evidence)

    def test_05_duplicate_pipeline_stage(self):

        evidence = self.valid_evidence()

        evidence["pipeline"][1] = deepcopy(
            evidence["pipeline"][0]
        )

        self.reject_at_coordinator(evidence)

    def test_06_failed_validation_record(self):

        evidence = self.valid_evidence()

        evidence["validation_checks"][
            "reference_integrity"
        ] = False

        self.reject_at_coordinator(evidence)

    def test_07_missing_validation_record(self):

        evidence = self.valid_evidence()

        del evidence["validation_checks"][
            "query_consistency"
        ]

        self.reject_at_coordinator(evidence)

    def test_08_valid_api_release(self):

        result = self.security.validate(
            self.integrated()
        )

        self.assertIs(result["allowed"], True)

    def test_09_outer_pipeline_removed(self):

        report = self.integrated()

        del report["unified_evidence"]["pipeline"]

        result = self.security.validate(report)

        self.assertIs(result["allowed"], False)

    def test_10_nested_pipeline_removed(self):

        report = self.integrated()

        evidence = report["unified_evidence"]

        del evidence[
            "evidence_intelligence"
        ]["pipeline"]

        result = self.security.validate(report)

        self.assertIs(result["allowed"], False)

    def test_11_outer_record_altered(self):

        report = deepcopy(self.integrated())

        evidence = report["unified_evidence"]

        evidence["pipeline"] = deepcopy(
            evidence["pipeline"]
        )

        evidence["pipeline"][0][
            "processing_time_ms"
        ] = 999

        result = self.security.validate(report)

        self.assertIs(result["allowed"], False)

    def test_12_invalid_boolean_record(self):

        report = self.integrated()

        report["unified_evidence"][
            "validation_checks"
        ]["query_consistency"] = 1

        result = self.security.validate(report)

        self.assertIs(result["allowed"], False)

    def test_13_matching_but_invalid_records(self):

        report = self.integrated()

        evidence = report["unified_evidence"]

        evidence["pipeline"] = []

        evidence["evidence_intelligence"][
            "pipeline"
        ] = []

        result = self.security.validate(report)

        self.assertIs(result["allowed"], False)

    def test_14_general_conversation_unaffected(self):

        result = self.fixture.unified.integrate(
            "Hello",
            self.fixture.language_fixture(
                intent="greeting"
            )
        )

        self.assertEqual(
            result["communication_path"], "GENERAL"
        )

        self.assertIs(
            result["response_release_allowed"], True
        )

        self.fixture.engine.answer.assert_not_called()

    def test_15_http_release_rejects_empty_records(self):

        fixture = api.UnifiedAPISecurityTests()

        self.addCleanup(fixture.doCleanups)

        fixture.setUp()

        report = deepcopy(fixture.valid)

        evidence = report["unified_evidence"]

        evidence["pipeline"] = []

        evidence["evidence_intelligence"][
            "pipeline"
        ] = []

        fixture.engine.respond.return_value = report

        response = fixture.post()

        self.assertGreaterEqual(
            response.status_code, 400
        )

        body = response.get_json()

        self.assertNotIn("final_response", body)
        self.assertNotIn("unified_evidence", body)

        self.assertFalse(fixture.lock.locked())


if __name__ == "__main__":
    unittest.main()
