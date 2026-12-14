import unittest
import tempfile
from pathlib import Path

from core.ethics import EthicsEngine
from core.knowledge_library import KnowledgeLibrary


class KnowledgeLibraryTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)

        self.ethics = EthicsEngine(
            database=root / "safety.db"
        )

        self.library = KnowledgeLibrary(
            database=root / "library.db",
            ethics=self.ethics
        )

        self.entry = {
            "title": "Gravity",
            "category": "Physics",
            "domain": "Scientific advancement",
            "content": "Gravity is an interaction associated with mass and energy.",
            "keywords": "gravity mass spacetime",
            "source": "https://science.nasa.gov/"
        }

    def tearDown(self):
        self.temp.cleanup()

    def add(self):
        return self.library.add_entry(
            self.entry, operator_enabled=True
        )

    def test_01_empty_database(self):
        self.assertEqual(
            self.library.status()["total_entries"], 0
        )

    def test_02_authorization(self):
        self.assertEqual(
            self.library.add_entry(self.entry)["status"],
            "APPROVAL_REQUIRED"
        )

    def test_03_storage(self):
        self.assertEqual(self.add()["status"], "STORED")

    def test_04_duplicate(self):
        self.add()
        self.assertEqual(self.add()["status"], "DUPLICATE")

    def test_05_pending_review(self):
        self.add()
        self.assertEqual(self.library.search("gravity"), [])

    def test_06_search_pending(self):
        self.add()
        self.assertEqual(
            len(self.library.search(
                "What is gravity?", reviewed_only=False
            )), 1
        )

    def test_07_review_authorization(self):
        result = self.add()
        self.assertEqual(
            self.library.review_entry(
                result["id"], True
            )["status"],
            "APPROVAL_REQUIRED"
        )

    def test_08_approved_search(self):
        result = self.add()
        self.library.review_entry(
            result["id"], True, operator_enabled=True
        )
        self.assertEqual(
            self.library.search("gravity")[0]["title"],
            "Gravity"
        )

    def test_09_rejected_search(self):
        result = self.add()
        self.library.review_entry(
            result["id"], False, operator_enabled=True
        )
        self.assertEqual(self.library.search("gravity"), [])

    def test_10_unknown_question(self):
        self.add()
        self.assertEqual(
            self.library.search(
                "zorbax", reviewed_only=False
            ), []
        )

    def test_11_invalid_category(self):
        self.entry["category"] = "Invalid"
        self.assertEqual(
            self.add()["status"], "INVALID_CATEGORY"
        )

    def test_12_invalid_source(self):
        self.entry["source"] = "not a url"
        self.assertEqual(
            self.add()["status"], "INVALID_SOURCE"
        )

    def test_13_private_information(self):
        self.entry["content"] += " test@example.com"
        self.assertEqual(
            self.add()["status"], "PRIVATE_INFORMATION"
        )

    def test_14_persistence(self):
        self.add()
        reopened = KnowledgeLibrary(
            database=self.library.database,
            ethics=self.ethics
        )
        self.assertEqual(
            reopened.status()["total_entries"], 1
        )

    def test_15_shutdown_storage(self):
        self.ethics.emergency_shutdown()
        self.assertEqual(self.add()["status"], "STOPPED")

    def test_16_shutdown_search(self):
        self.add()
        self.ethics.emergency_shutdown()
        self.assertEqual(
            self.library.search(
                "gravity", reviewed_only=False
            ), []
        )

    def test_17_shutdown_review(self):
        result = self.add()
        self.ethics.emergency_shutdown()
        self.assertEqual(
            self.library.review_entry(
                result["id"], True, operator_enabled=True
            )["status"], "STOPPED"
        )

    def test_18_safe_search_expression(self):
        self.add()
        results = self.library.search(
            'gravity OR "*"', reviewed_only=False
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(
            self.library.status()["total_entries"], 1
        )

    def test_19_invalid_domain(self):
        self.entry["domain"] = "Invalid"
        self.assertEqual(
            self.add()["status"], "INVALID_DOMAIN"
        )

    def test_20_review_cannot_repeat(self):
        result = self.add()
        self.library.review_entry(
            result["id"], True, operator_enabled=True
        )
        self.assertEqual(
            self.library.review_entry(
                result["id"], False, operator_enabled=True
            )["status"], "NOT_PENDING"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
