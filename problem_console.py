import json

from core.problem_solver import ProblemSolver


def display(data):

    print(json.dumps(data, indent=4))


def constraints_input():

    budget = input(
        "Maximum budget (blank for none): "
    ).strip()

    days = input(
        "Maximum days (blank for none): "
    ).strip()

    return {
        "budget": float(budget) if budget else None,
        "days": float(days) if days else None
    }


def main():

    solver = ProblemSolver()

    last_report = None

    while True:

        print("\n" + "=" * 55)
        print("AEGIS ADVANCED PROBLEM SOLVING")
        print("=" * 55)

        print("1. Intelligence status")
        print("2. Analyze a problem")
        print("3. View problem decomposition")
        print("4. Compare candidate solutions")
        print("5. View supporting evidence")
        print("6. Save reviewed solution")
        print("7. Record outcome feedback")
        print("8. Solution history")
        print("9. Emergency shutdown")
        print("10. Resume intelligence")
        print("11. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                display(solver.status())

            elif choice == "2":

                problem = input("Describe problem: ")

                constraints = constraints_input()

                last_report = solver.solve(
                    problem,
                    constraints
                )

                display(last_report)

            elif choice in ("3", "4", "5"):

                if solver.ethics.is_shutdown():

                    print("Intelligence stopped.")
                    continue

                if not last_report:

                    print("Analyze a problem first.")
                    continue

                keys = {
                    "3": "decomposition",
                    "4": "candidates",
                    "5": "evidence"
                }

                display(
                    last_report.get(
                        keys[choice], []
                    )
                )

            elif choice == "6":

                if not last_report:

                    print("Analyze a problem first.")
                    continue

                strategy = input(
                    "Strategy ID: "
                ).strip()

                if input(
                    "Confirm reviewed plan? (yes/no): "
                ).lower() == "yes":

                    display(solver.save_solution(
                        last_report["problem"],
                        strategy,
                        last_report["constraints"],
                        operator_enabled=True
                    ))

            elif choice == "7":

                solution_id = input(
                    "Saved solution ID: "
                ).strip()

                answer = input(
                    "Successful outcome? (yes/no): "
                ).strip().lower()

                if answer not in ("yes", "no"):

                    print("Enter yes or no.")
                    continue

                if input(
                    "Confirm reviewed outcome? (yes/no): "
                ).lower() == "yes":

                    display(solver.record_feedback(
                        solution_id,
                        answer == "yes",
                        operator_enabled=True
                    ))

            elif choice == "8":

                display(solver.history())

            elif choice == "9":

                if input(
                    "Confirm shutdown? (yes/no): "
                ).lower() == "yes":

                    display(
                        solver.ethics.emergency_shutdown()
                    )

                    last_report = None

            elif choice == "10":

                if input(
                    "Confirm resume? (yes/no): "
                ).lower() == "yes":

                    display(
                        solver.ethics.operator_resume()
                    )

            elif choice == "11":

                break

            else:

                print("Invalid option.")

        except Exception as error:

            print(
                type(error).__name__,
                str(error)
            )


if __name__ == "__main__":
    main()
