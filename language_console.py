import json

from core.language import LanguageIntelligence
from core.vocabulary import Vocabulary
from core.language_neural import LanguageClassifier
from core.semantics import INTENTS


def display(data):

    print(json.dumps(data, indent=4))


def main():

    language = LanguageIntelligence()
    vocabulary = Vocabulary()
    classifier = LanguageClassifier()

    previous_topic = None

    while True:

        print("\n" + "=" * 55)
        print("AEGIS INDEPENDENT LANGUAGE INTELLIGENCE")
        print("=" * 55)

        print("1. Communicate with AEGIS")
        print("2. Analyze a sentence")
        print("3. View vocabulary")
        print("4. Review vocabulary example")
        print("5. Record language training example")
        print("6. View neural training readiness")
        print("7. Train language classifier")
        print("8. Test neural intent prediction")
        print("9. Clear conversation context")
        print("10. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                message = input("\nYou: ")

                result = language.respond(
                    message,
                    previous_topic
                )

                print(
                    "\nAEGIS:",
                    result.get(
                        "response",
                        result.get("status")
                    )
                )

                if result.get("topic"):

                    previous_topic = result["topic"]

                if result.get("intent"):

                    print(
                        "\nRecognized intent:",
                        result["intent"]
                    )

                    print(
                        "Recognized topic:",
                        result.get("topic")
                    )

            elif choice == "2":

                message = input("Enter sentence: ")

                if language.ethics.is_shutdown():

                    print("STOPPED")
                    continue

                if language.ethics.detect_private_information(
                    message
                ):

                    print("Remove private information.")
                    continue

                display(
                    language.semantics.analyze(
                        message,
                        previous_topic
                    )
                )

            elif choice == "3":

                display(vocabulary.status())

            elif choice == "4":

                text = input(
                    "Enter reviewed text: "
                )

                confirm = input(
                    "Save vocabulary? (yes/no): "
                ).strip().lower()

                if confirm == "yes":

                    display(
                        vocabulary.learn(
                            text,
                            operator_enabled=True
                        )
                    )

            elif choice == "5":

                text = input(
                    "Enter training sentence: "
                )

                for index, intent in enumerate(
                    INTENTS, start=1
                ):

                    print(f"{index}. {intent}")

                selection = int(
                    input("Correct intent: ")
                )

                if not 1 <= selection <= len(INTENTS):

                    print("Invalid selection.")
                    continue

                confirm = input(
                    "Save reviewed example? (yes/no): "
                ).strip().lower()

                if confirm == "yes":

                    display(
                        classifier.record_example(
                            text,
                            INTENTS[selection - 1],
                            operator_enabled=True
                        )
                    )

            elif choice == "6":

                display(classifier.readiness())

            elif choice == "7":

                confirm = input(
                    "Authorize neural training? (yes/no): "
                ).strip().lower()

                if confirm == "yes":

                    display(
                        classifier.train(
                            epochs=100,
                            operator_enabled=True
                        )
                    )

            elif choice == "8":

                text = input(
                    "Enter test sentence: "
                )

                display(classifier.predict(text))

            elif choice == "9":

                previous_topic = None

                print(
                    "Conversation context cleared."
                )

            elif choice == "10":

                print("Exiting language intelligence.")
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
