import json

from core.autonomy import AutonomyEngine


def display(data):

    print(json.dumps(
        data,
        indent=2,
        ensure_ascii=False
    ))


def main():

    aegis = AutonomyEngine()

    while True:

        print("\n" + "=" * 55)
        print("AEGIS AI - AUTONOMOUS INTELLIGENCE")
        print("=" * 55)

        print("1. View system status")
        print("2. Evaluate mission objectives")
        print("3. Run one intelligence cycle")
        print("4. Run bounded autonomous session")
        print("5. Review activity history")
        print("6. Propose internet research")
        print("7. Emergency shutdown")
        print("8. Exit")

        choice = input(
            "\nSelect an option: "
        ).strip()

        if choice == "1":

            display(aegis.system_status())

        elif choice == "2":

            display(
                aegis.evaluate_objectives()
            )

        elif choice in {"3", "4"}:

            if aegis.should_stop():

                print("AEGIS is stopped.")
                continue

            cycles = 1

            if choice == "4":

                try:

                    cycles = int(input(
                        "Number of cycles (1-5): "
                    ))

                except ValueError:

                    print("Invalid number.")
                    continue

            answer = input(
                "Authorize this session? (yes/no): "
            ).strip().lower()

            if answer != "yes":

                print("Session cancelled.")
                continue

            print(
                "\nRunning intelligence cycles..."
            )

            display(
                aegis.run_session(
                    cycles=cycles,
                    operator_enabled=True
                )
            )

        elif choice == "5":

            display(
                aegis.get_activity_history(20)
            )

        elif choice == "6":

            objective = aegis.select_objective()

            if objective is None:

                print("No objective available.")
                continue

            topic = objective["topic"]

            plan = aegis.create_research_plan(
                topic
            )

            display(plan)

            urls = plan.get(
                "candidate_urls", []
            )

            if not urls:

                print("No approved websites.")
                continue

            url = input(
                "Enter URL or press Enter "
                "for first suggestion: "
            ).strip() or urls[0]

            request = (
                aegis.request_research_approval(
                    topic,
                    url
                )
            )

            if request["status"] != "PENDING":

                display(request)
                continue

            approval_id = request["approval_id"]

            print("Proposed website:", url)

            answer = input(
                "Authorize retrieval? (yes/no): "
            ).strip().lower()

            review = aegis.ethics.operator_review(
                approval_id,
                "research_public_information",
                {"url": url},
                approve=(answer == "yes")
            )

            if review["status"] != "APPROVED":

                print("Research rejected.")
                continue

            report = (
                aegis.execute_approved_research(
                    topic,
                    url,
                    approval_id
                )
            )

            print(
                "Research status:",
                report["status"]
            )

            for candidate in report.get(
                "candidates", []
            ):

                if aegis.should_stop():
                    break

                print("\nUNVERIFIED OBSERVATION")

                print(candidate["information"])
                print("Source:", candidate["source"])

                request = (
                    aegis.research.request_storage(
                        candidate
                    )
                )

                if request["status"] != "PENDING":
                    continue

                approval_id = request["approval_id"]

                answer = input(
                    "Store observation? (yes/no): "
                ).strip().lower()

                review = (
                    aegis.ethics.operator_review(
                        approval_id,
                        "store_observation",
                        aegis.research.observation_payload(
                            candidate
                        ),
                        approve=(answer == "yes")
                    )
                )

                if review["status"] == "APPROVED":

                    result = (
                        aegis.research.store_observation(
                            candidate,
                            approval_id
                        )
                    )

                    display(result)

        elif choice == "7":

            answer = input(
                "Activate emergency shutdown? "
                "(yes/no): "
            ).strip().lower()

            if answer == "yes":

                display(
                    aegis.emergency_shutdown()
                )

                break

        elif choice == "8":

            print("AEGIS console closed.")
            break

        else:

            print("Invalid option.")


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:

        print("\nAEGIS session interrupted.")
