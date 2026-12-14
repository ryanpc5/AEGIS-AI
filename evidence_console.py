import json

from core.ethics import EthicsEngine
from core.evidence_intelligence import EvidenceIntelligence
from core.knowledge_library import KnowledgeLibrary


class EvidenceConsole:

    VERSION = "1.0.0"

    def __init__(self):

        self.ethics = EthicsEngine()

        self.engine = EvidenceIntelligence(
            ethics=self.ethics
        )

        self.library = KnowledgeLibrary(
            ethics=self.ethics
        )

        self.last_result = None

    def separator(self):

        print("=" * 65)

    def menu(self):

        self.separator()

        print("AEGIS AI")
        print("UNIFIED EVIDENCE INTELLIGENCE CONSOLE")
        print("VERSION:", self.VERSION)

        self.separator()

        if self.ethics.is_shutdown():
            print("SYSTEM STATUS: STOPPED")
        else:
            print("SYSTEM STATUS: OPERATIONAL")

        self.separator()

        print("1. Communicate with AEGIS")
        print("2. Inspect last intelligence pipeline")
        print("3. Inspect scientific evidence")
        print("4. Inspect answer validation")
        print("5. Intelligence system status")
        print("6. Scientific knowledge library")
        print("7. Clear temporary conversation")
        print("8. Emergency shutdown")
        print("9. Resume operations")
        print("0. Exit console")

        self.separator()

    def communicate(self):

        if self.ethics.is_shutdown():

            print("AEGIS is currently stopped.")
            return

        self.separator()

        print("AEGIS SCIENTIFIC COMMUNICATION")
        print("Type /back to return to the menu.")
        print("Questions must contain 1-500 characters.")

        self.separator()

        while True:

            if self.ethics.is_shutdown():

                self.last_result = None

                print("AEGIS has been stopped.")
                return

            question = input("\nYOU: ").strip()

            if question.lower() == "/back":
                return

            if not question:
                continue

            result = self.engine.answer(question)

            if self.ethics.is_shutdown():

                self.last_result = None

                print("AEGIS has been stopped.")
                return

            self.last_result = result

            print()
            print("AEGIS:")
            print()

            print(
                result.get(
                    "answer",
                    "No response available."
                )
            )

            print()

            print(
                "Processing time:",
                result.get(
                    "processing_time_ms", 0
                ),
                "ms"
            )

            print(
                "Validation passed:",
                result.get(
                    "validation_passed", False
                )
            )

            print(
                "Scientific answer available:",
                result.get(
                    "scientific_answer_available",
                    False
                )
            )

    def available_result(self):

        if self.ethics.is_shutdown():

            self.last_result = None

            print("AEGIS is currently stopped.")
            return False

        if self.last_result is None:

            print("No previous intelligence result.")
            return False

        return True

    def inspect_pipeline(self):

        if not self.available_result():
            return

        self.separator()

        print("INTELLIGENCE PIPELINE")

        self.separator()

        for stage in self.last_result.get(
            "pipeline", []
        ):

            print("STAGE:", stage["stage"])
            print("STATUS:", stage["status"])
            print("COMPLETED:", stage["completed"])

            print(
                "PROCESSING TIME:",
                stage["processing_time_ms"],
                "ms"
            )

            print("-" * 65)

    def inspect_evidence(self):

        if not self.available_result():
            return

        self.separator()

        print("SCIENTIFIC EVIDENCE")

        self.separator()

        print(
            json.dumps(
                self.last_result.get(
                    "claims", []
                ),
                indent=4,
                ensure_ascii=False
            )
        )

        print()
        print("REFERENCES:")

        print(
            json.dumps(
                self.last_result.get(
                    "references", []
                ),
                indent=4,
                ensure_ascii=False
            )
        )

        print()
        print("EVIDENCE COUNTS:")

        print(
            json.dumps(
                self.last_result.get(
                    "evidence_counts", {}
                ),
                indent=4
            )
        )

    def inspect_validation(self):

        if not self.available_result():
            return

        self.separator()

        print("ANSWER VALIDATION")

        self.separator()

        checks = self.last_result.get(
            "validation_checks", {}
        )

        for name, passed in checks.items():

            print(
                name,
                ":",
                "PASSED" if passed else "FAILED"
            )

        print()

        print(
            "TOTAL CHECKS:",
            self.last_result.get(
                "validation_checks_total", 0
            )
        )

        print(
            "PASSED:",
            self.last_result.get(
                "validation_checks_passed", 0
            )
        )

        print(
            "FAILED:",
            self.last_result.get(
                "validation_checks_failed", 0
            )
        )

    def system_status(self):

        self.separator()

        print("INTELLIGENCE SYSTEM STATUS")

        self.separator()

        print(
            json.dumps(
                self.engine.status(),
                indent=4
            )
        )

    def library_status(self):

        if self.ethics.is_shutdown():

            print("AEGIS is currently stopped.")
            return

        self.separator()

        print("SCIENTIFIC KNOWLEDGE LIBRARY")

        self.separator()

        print(
            json.dumps(
                self.library.status(),
                indent=4
            )
        )

    def clear_conversation(self):

        self.last_result = None

        print("Temporary intelligence result cleared.")
        print("Persistent knowledge remains unchanged.")

    def emergency_shutdown(self):

        confirmation = input(
            "Type SHUTDOWN to confirm: "
        ).strip()

        if confirmation != "SHUTDOWN":

            print("Shutdown cancelled.")
            return

        self.last_result = None

        print(
            self.ethics.emergency_shutdown()
        )

        print("Local AEGIS shutdown requested.")

    def resume(self):

        confirmation = input(
            "Type RESUME to confirm: "
        ).strip()

        if confirmation != "RESUME":

            print("Resumption cancelled.")
            return

        print(
            self.ethics.operator_resume()
        )

        print(
            "SHUTDOWN ACTIVE:",
            self.ethics.is_shutdown()
        )

    def run(self):

        operations = {
            "1": self.communicate,
            "2": self.inspect_pipeline,
            "3": self.inspect_evidence,
            "4": self.inspect_validation,
            "5": self.system_status,
            "6": self.library_status,
            "7": self.clear_conversation,
            "8": self.emergency_shutdown,
            "9": self.resume
        }

        while True:

            self.menu()

            choice = input(
                "Select an option: "
            ).strip()

            if choice == "0":

                self.last_result = None

                print("Evidence console closed.")
                return

            operation = operations.get(choice)

            if operation is None:

                print("Invalid option.")
                continue

            operation()

            input("\nPress Enter to continue...")


if __name__ == "__main__":

    try:

        EvidenceConsole().run()

    except (KeyboardInterrupt, EOFError):

        print("\nEvidence console closed.")
