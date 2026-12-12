import json

from core.conversation_memory import ConversationMemory
from core.memory_language import MemoryLanguage


def display(data):

    print(json.dumps(data, indent=4))


def main():

    memory = ConversationMemory()
    intelligence = MemoryLanguage()

    previous_topic = None

    while True:

        print("\n" + "=" * 55)
        print("AEGIS LONG-TERM MEMORY INTELLIGENCE")
        print("=" * 55)

        print("1. Memory status")
        print("2. Save reviewed memory")
        print("3. Recall relevant memories")
        print("4. List saved memories")
        print("5. Communicate with AEGIS")
        print("6. Correct a memory")
        print("7. Delete a memory")
        print("8. Delete all memories")
        print("9. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                display(memory.status())

            elif choice == "2":

                print(
                    "Categories: episodic, "
                    "semantic, preference"
                )

                category = input(
                    "Category: "
                ).strip().lower()

                topic = input("Topic: ")

                content = input("Memory: ")

                importance = float(
                    input("Importance (0 to 1): ")
                )

                confirm = input(
                    "Save reviewed memory? (yes/no): "
                )

                if confirm.lower() == "yes":

                    display(memory.remember(
                        category,
                        topic,
                        content,
                        importance,
                        operator_enabled=True
                    ))

            elif choice == "3":

                display(memory.recall(
                    input("Search memories: ")
                ))

            elif choice == "4":

                display(memory.list_memories())

            elif choice == "5":

                message = input("You: ")

                result = intelligence.respond(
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

            elif choice == "6":

                memory_id = int(
                    input("Memory ID: ")
                )

                content = input(
                    "Corrected memory: "
                )

                if input(
                    "Confirm correction? (yes/no): "
                ).lower() == "yes":

                    display(memory.correct(
                        memory_id,
                        content,
                        operator_enabled=True
                    ))

            elif choice == "7":

                memory_id = int(
                    input("Memory ID: ")
                )

                if input(
                    "Confirm deletion? (yes/no): "
                ).lower() == "yes":

                    display(memory.forget(
                        memory_id,
                        operator_enabled=True
                    ))

            elif choice == "8":

                confirmation = input(
                    "Type DELETE ALL MEMORIES: "
                )

                display(memory.clear(
                    confirmation,
                    operator_enabled=True
                ))

            elif choice == "9":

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
