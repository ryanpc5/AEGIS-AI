import json

from core.ethics import EthicsEngine
from core.knowledge_retrieval import KnowledgeRetrieval
from core.memory_language import MemoryLanguage
from core.knowledge_library import KnowledgeLibrary


def display(value):

    print(json.dumps(
        value,
        indent=2,
        ensure_ascii=False
    ))


def main():

    ethics = EthicsEngine()
    retrieval = KnowledgeRetrieval()
    language = MemoryLanguage()
    library = KnowledgeLibrary()

    previous_topic = None

    while True:

        print("\n" + "=" * 60)
        print("AEGIS UNIFIED KNOWLEDGE RETRIEVAL")
        print("=" * 60)

        print("1. System status")
        print("2. Unified knowledge search")
        print("3. Communicate with AEGIS")
        print("4. Scientific library status")
        print("5. Clear conversation context")
        print("6. Emergency shutdown")
        print("7. Resume intelligence")
        print("8. Exit")

        choice = input("Select: ").strip()

        if choice == "1":

            display({
                "system": "AEGIS AI",
                "module": "Unified Knowledge Retrieval",
                "shutdown_active": ethics.is_shutdown(),
                "knowledge_systems": 4,
                "external_ai_used": False,
                "automatic_training": False
            })

        elif choice == "2":

            question = input("Question: ")

            display(retrieval.retrieve(question))

        elif choice == "3":

            question = input("You: ")

            result = language.respond(
                question,
                previous_topic
            )

            if result.get("status") == "RESPONDED":

                print("\nAEGIS:")
                print(result["response"])

                previous_topic = (
                    result.get("topic")
                    or previous_topic
                )

            else:
                display(result)

        elif choice == "4":

            display(library.status())

        elif choice == "5":

            previous_topic = None
            print("Conversation context cleared.")

        elif choice == "6":

            display(ethics.emergency_shutdown())

        elif choice == "7":

            confirmation = input(
                "Type RESUME to authorize: "
            )

            if confirmation == "RESUME":
                display(ethics.operator_resume())

        elif choice == "8":

            print("Retrieval console closed.")
            break

        else:

            print("Invalid selection.")


if __name__ == "__main__":
    main()
