import json

from config import RESEARCH_TOPICS
from core.hybrid import HybridIntelligence


def display(data):
    print(json.dumps(data, indent=4))


def select_topic():

    print("\nAVAILABLE RESEARCH TOPICS")

    for index, topic in enumerate(
        RESEARCH_TOPICS, start=1
    ):
        print(f"{index}. {topic}")

    try:
        choice = int(input("Select topic: "))

        if 1 <= choice <= len(RESEARCH_TOPICS):
            return RESEARCH_TOPICS[choice - 1]

    except ValueError:
        pass

    print("Invalid topic.")
    return None


def main():

    hybrid = HybridIntelligence()

    while True:

        print("\n" + "=" * 50)
        print("AEGIS HYBRID INTELLIGENCE")
        print("=" * 50)

        print("1. Hybrid intelligence status")
        print("2. Analyze research topic")
        print("3. Rank research priorities")
        print("4. Record reviewed feedback")
        print("5. View training readiness")
        print("6. Train hybrid neural network")
        print("7. View training history")
        print("8. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":
                display(hybrid.status())

            elif choice == "2":

                topic = select_topic()

                if topic:
                    display(
                        hybrid.recommend(topic)
                    )

            elif choice == "3":
                display(hybrid.rank_topics())

            elif choice == "4":

                topic = select_topic()

                if not topic:
                    continue

                recommendation = (
                    hybrid.recommend(topic)
                )

                display(recommendation)

                if recommendation.get(
                    "status"
                ) != "ANALYZED":
                    continue

                answer = input(
                    "Would researching this topic "
                    "now be useful? (yes/no): "
                ).strip().lower()

                if answer not in ("yes", "no"):
                    print("Feedback cancelled.")
                    continue

                confirm = input(
                    "Save this reviewed example? "
                    "(yes/no): "
                ).strip().lower()

                if confirm == "yes":

                    display(
                        hybrid.record_feedback(
                            topic,
                            useful=answer == "yes",
                            operator_enabled=True
                        )
                    )

            elif choice == "5":
                display(
                    hybrid.training_readiness()
                )

            elif choice == "6":

                display(
                    hybrid.training_readiness()
                )

                confirm = input(
                    "Authorize hybrid training? "
                    "(yes/no): "
                ).strip().lower()

                if confirm == "yes":

                    display(
                        hybrid.train(
                            epochs=1000,
                            operator_enabled=True
                        )
                    )

            elif choice == "7":
                display(hybrid.history()[-20:])

            elif choice == "8":
                print("Exiting hybrid console.")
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
