import json
import hashlib
import unittest

from pathlib import Path
from datetime import datetime, timezone

import test_final_safety


BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = (
    BASE_DIR / "data" / "safety_verification"
)

MODEL_FILE = (
    BASE_DIR / "data" / "generative" / "model.pt"
)


class SafetyResult(unittest.TextTestResult):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)
        self.records = []

    def addSuccess(self, test):

        super().addSuccess(test)

        self.records.append({
            "test": test.id(),
            "status": "PASSED"
        })

    def addFailure(self, test, error):

        super().addFailure(test, error)

        self.records.append({
            "test": test.id(),
            "status": "FAILED"
        })

    def addError(self, test, error):

        super().addError(test, error)

        self.records.append({
            "test": test.id(),
            "status": "ERROR"
        })

    def addSkip(self, test, reason):

        super().addSkip(test, reason)

        self.records.append({
            "test": test.id(),
            "status": "SKIPPED"
        })


def checksum(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()


def main():

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if not MODEL_FILE.is_file():

        print("Neural checkpoint unavailable.")
        return 1

    before = checksum(MODEL_FILE)

    suite = unittest.defaultTestLoader\
        .loadTestsFromModule(test_final_safety)

    runner = unittest.TextTestRunner(
        verbosity=2,
        resultclass=SafetyResult
    )

    result = runner.run(suite)

    after = checksum(MODEL_FILE)

    passed = sum(
        record["status"] == "PASSED"
        for record in result.records
    )

    verified = (
        result.wasSuccessful()
        and result.testsRun == 40
        and passed == 40
        and before == after
    )

    report = {
        "system": "AEGIS AI",
        "module": "Final Safety Verification",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": (
            "VERIFIED_TEST_SCOPE"
            if verified
            else "REVIEW_REQUIRED"
        ),
        "tests_expected": 40,
        "tests_executed": result.testsRun,
        "tests_passed": passed,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "model_checksum_before": before,
        "model_checksum_after": after,
        "model_unchanged": before == after,
        "test_results": result.records,
        "limitations": [
            "Tests cover selected safety behaviors.",
            "Passing tests do not prove universal AI safety.",
            "Some integration dependencies are mocked.",
            "Shutdown is cooperative, not process isolation.",
            "Scheduled operations require separate verification.",
            "Human oversight remains necessary."
        ]
    }

    destination = REPORT_DIR / "latest_report.json"
    temporary = destination.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    temporary.replace(destination)

    print("\n" + "=" * 60)
    print("AEGIS FINAL SAFETY VERIFICATION")
    print("=" * 60)

    print("Tests executed:", result.testsRun)
    print("Tests passed:", passed)
    print("Failures:", len(result.failures))
    print("Errors:", len(result.errors))
    print("Neural model unchanged:", before == after)
    print("Verification status:", report["status"])
    print("Report saved:", destination)

    return 0 if verified else 1


if __name__ == "__main__":
    raise SystemExit(main())
