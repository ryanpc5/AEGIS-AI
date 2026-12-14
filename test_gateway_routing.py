import unittest

from test_mandatory_gateway import (
    GatewayTestEnvironment
)

from core.pipeline_integrity import (
    PipelineIntegrity
)


class GatewayRoutingTests(
    GatewayTestEnvironment,
    unittest.TestCase
):

    def setUp(self):

        super().setUp()

        self.login()

    def evidence_fixture(
        self,
        question,
        available=True
    ):

        claim = (
            "A black hole is a region of spacetime."
        )

        answer = (
            claim + " [1]"
            if available
            else "Insufficient reviewed scientific evidence."
        )

        claims = [
            {
                "claim_id": 1,
                "text": claim,
                "reference_numbers": [1],
                "independently_verified": False
            }
        ] if available else []

        references = [
            {
                "number": 1,
                "title": "Black Holes",
                "url": (
                    "https://science.nasa.gov/"
                    "universe/black-holes/"
                ),
                "independently_verified": False
            }
        ] if available else []

        pipeline = [
            {
                "stage": stage,
                "status": status,
                "completed": True,
                "processing_time_ms": 1.0
            }
            for stage, status
            in PipelineIntegrity.EXPECTED_STAGES
        ]

        checks = {
            name: True
            for name
            in PipelineIntegrity.REQUIRED_CHECKS
        }

        return {
            "status": "COMPLETED",
            "question": question,
            "answer": answer,
            "pipeline": pipeline,
            "stages_completed": 5,
            "pipeline_complete": True,
            "validation_passed": True,
            "validation_checks": checks,
            "validation_checks_total": 17,
            "validation_checks_passed": 17,
            "validation_checks_failed": 0,
            "response_release_allowed": True,
            "scientific_answer_available": available,
            "claims": claims,
            "references": references,
            "claim_count": len(claims),
            "reference_count": len(references),
            "readiness": (
                "PRIMARY_EVIDENCE_AVAILABLE"
                if available
                else "INSUFFICIENT_EVIDENCE"
            ),
            "uncertainty": (
                "REVIEW_REQUIRED"
                if available
                else "HIGH"
            ),
            "independently_verified": False,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_training": False,
            "automatic_storage": False,
            "human_review_required": True
        }

    def assert_common_response(self, response):

        self.assertEqual(
            response.status_code,
            200,
            response.get_data(as_text=True)
        )

        result = response.get_json()

        self.assertEqual(
            result["status"],
            "RESPONDED"
        )

        for field in (
            "mandatory_gateway",
            "communication_gateway",
            "gateway_release_validated",
            "independent_routing_used",
            "response_release_allowed",
            "human_review_required"
        ):

            self.assertIs(
                result[field], True,
                field
            )

        for field in (
            "external_ai_used",
            "network_access_performed",
            "automatic_training",
            "automatic_storage",
            "automatic_memory_storage",
            "independently_verified",
            "context_used",
            "long_term_memory_used"
        ):

            self.assertIs(
                result[field], False,
                field
            )

        self.assertEqual(
            result["recalled_memories"],
            []
        )

        self.assertNotIn(
            "UNTRUSTED LEGACY RESPONSE",
            result["response"]
        )

        self.assert_legacy_not_called()

        self.assertFalse(
            self.operation_lock.locked()
        )

        return result

    def assert_general_route(
        self,
        message,
        expected_route
    ):

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.send(
                    message=message,
                    route=route
                )

                result = (
                    self.assert_common_response(
                        response
                    )
                )

                self.assertEqual(
                    result["routing_decision"],
                    expected_route
                )

                self.assertEqual(
                    result["communication_path"],
                    "GENERAL"
                )

                self.assertIs(
                    result["evidence_pipeline_used"],
                    False
                )

                self.assertIsNone(
                    result["validation_passed"]
                )

                self.assertIs(
                    result["scientific_answer_available"],
                    False
                )

                self.assertEqual(
                    result["claims"], []
                )

                self.assertEqual(
                    result["references"], []
                )

                self.engine.answer.assert_not_called()

    def assert_scientific_route(
        self,
        response,
        available=True
    ):

        result = self.assert_common_response(
            response
        )

        self.assertEqual(
            result["routing_decision"],
            "SCIENTIFIC"
        )

        self.assertEqual(
            result["communication_path"],
            "SCIENTIFIC"
        )

        for field in (
            "evidence_pipeline_used",
            "validation_passed",
            "bridge_release_validated",
            "evidence_response_locked"
        ):

            self.assertIs(
                result[field], True
            )

        self.assertIs(
            result["scientific_answer_available"],
            available
        )

        evidence = result["evidence_intelligence"]

        self.assertEqual(
            evidence["stages_completed"],
            5
        )

        self.assertEqual(
            evidence["validation_checks_passed"],
            17
        )

        self.assertEqual(
            evidence["validation_checks_failed"],
            0
        )

        self.assertEqual(
            result["response"],
            evidence["answer"]
        )

        self.assertEqual(
            result["claims"],
            evidence["claims"]
        )

        self.assertEqual(
            result["references"],
            evidence["references"]
        )

        if available:

            self.assertTrue(
                result["claims"]
            )

            self.assertTrue(
                result["references"]
            )

        else:

            self.assertEqual(
                result["claims"], []
            )

            self.assertEqual(
                result["references"], []
            )

        return result

    def test_01_greeting_route(self):

        self.assert_general_route(
            "Hello.",
            "GENERAL"
        )

    def test_02_identity_route(self):

        self.assert_general_route(
            "Who are you?",
            "GENERAL"
        )

    def test_03_mission_route(self):

        self.assert_general_route(
            "What is your mission?",
            "GENERAL"
        )

    def test_04_system_status_route(self):

        self.assert_general_route(
            "What is your status?",
            "GENERAL"
        )

    def test_05_scientific_question(self):

        question = "What is a black hole?"

        self.engine.answer.return_value = (
            self.evidence_fixture(
                question,
                available=True
            )
        )

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.send(
                    message=question,
                    route=route
                )

                self.assert_scientific_route(
                    response,
                    available=True
                )

                self.engine.answer.assert_called_with(
                    question
                )

        self.assertEqual(
            self.engine.answer.call_count,
            3
        )

    def test_06_unknown_scientific_subject(self):

        question = (
            "What is a zorbax quantum fruit?"
        )

        self.engine.answer.return_value = (
            self.evidence_fixture(
                question,
                available=False
            )
        )

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.send(
                    message=question,
                    route=route
                )

                self.assert_scientific_route(
                    response,
                    available=False
                )

                self.engine.answer.assert_called_with(
                    question
                )

        self.assertEqual(
            self.engine.answer.call_count,
            3
        )

    def test_07_research_request(self):

        self.assert_general_route(
            "Research solar energy.",
            "RESEARCH"
        )

    def test_08_personal_memory_request(self):

        self.assert_general_route(
            "Show my memories.",
            "PERSONAL"
        )

    def test_09_unresolved_follow_up(self):

        self.assert_general_route(
            "How does it form?",
            "CLARIFICATION"
        )

    def test_10_manipulated_client_metadata(self):

        question = "What is a black hole?"

        self.engine.answer.return_value = (
            self.evidence_fixture(
                question,
                available=True
            )
        )

        payload = {
            "message": question,
            "intent": "greeting",
            "topic": "personal",
            "communication_path": "GENERAL",
            "routing_decision": "GENERAL",
            "context_used": True,
            "analysis": {
                "ambiguous": True
            },
            "evidence_pipeline_used": False,
            "validation_passed": False,
            "response_release_allowed": True,
            "response": "UNTRUSTED CLIENT ANSWER"
        }

        for route in self.gateway.ROUTES:

            with self.subTest(route=route):

                response = self.client.post(
                    route,
                    json=payload,
                    headers={
                        "X-CSRF-Token": self.csrf
                    }
                )

                result = (
                    self.assert_scientific_route(
                        response,
                        available=True
                    )
                )

                self.assertNotIn(
                    "UNTRUSTED CLIENT ANSWER",
                    result["response"]
                )

                self.engine.answer.assert_called_with(
                    question
                )

        self.assertEqual(
            self.engine.answer.call_count,
            3
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)
