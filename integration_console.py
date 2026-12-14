import json

from core.integration import IntelligenceIntegration


def display(data):
    print(json.dumps(
        data,
        indent=4,
        ensure_ascii=False
    ))


def main():
    aegis = IntelligenceIntegration()

    while True:
        print("\n" + "=" * 60)
        print("AEGIS AI")
        print("INTELLIGENCE INTEGRATION SYSTEM")
        print("=" * 60)

        print("1. Integrated intelligence response")
        print("2. Advanced integrated problem solving")
        print("3. Intelligence system status")
        print("4. Emergency shutdown")
        print("5. Resume intelligence operations")
        print("6. Exit")

        choice = input("\nSelect operation: ").strip()

        try:
            if choice in ("1", "2"):
                prompt = input(
                    "\nEnter your question: "
                ).strip()

                count = int(
                    input(
                        "Maximum new tokens [40]: "
                    ).strip() or "40"
                )

                temperature = float(
                    input(
                        "Temperature [0.5]: "
                    ).strip() or "0.5"
                )

                result = aegis.respond(
                    prompt,
                    count=count,
                    temperature=temperature,
                    include_problem_solving=(
                        choice == "2"
                    )
                )

                display(result)

            elif choice == "3":
                display({
                    "system": "AEGIS AI",
                    "module": "Intelligence Integration",
                    "shutdown_active": aegis.stopped(),
                    "neural_checkpoint_available":
                        aegis.neural.checkpoint.exists(),
                    "knowledge_graph":
                        aegis.graph.status(),
                    "problem_solver":
                        aegis.problem_solver.status(),
                    "external_ai_used": False,
                    "automatic_training": False,
                    "automatic_execution": False
                })

            elif choice == "4":
                display(
                    aegis.ethics.emergency_shutdown()
                )

            elif choice == "5":
                confirmation = input(
                    "Type RESUME to confirm: "
                ).strip()

                if confirmation == "RESUME":
                    display(
                        aegis.ethics.operator_resume()
                    )
                else:
                    print("Resume cancelled.")

            elif choice == "6":
                print("Integration console closed.")
                break

            else:
                print("Invalid selection.")

        except ValueError as error:
            print("Input error:", error)

        except KeyboardInterrupt:
            print("\nOperation interrupted.")

        except Exception as error:
            print(
                "Operation failed:",
                type(error).__name__
            )


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nIntegration console closed.")
