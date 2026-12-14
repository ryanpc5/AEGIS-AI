import json

from core.knowledge_library import KnowledgeLibrary


library = KnowledgeLibrary()


def display(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main():

    while True:

        print("\n" + "=" * 55)
        print("AEGIS SCIENTIFIC KNOWLEDGE LIBRARY")
        print("=" * 55)

        print("1. Library status")
        print("2. Search reviewed knowledge")
        print("3. Search all knowledge")
        print("4. List knowledge entries")
        print("5. Review a knowledge entry")
        print("6. Exit")

        choice = input("Select: ").strip()

        if choice == "1":

            display(library.status())

        elif choice in {"2", "3"}:

            query = input("Search: ").strip()

            results = library.search(
                query,
                reviewed_only=(choice == "2")
            )

            if results:
                display(results)
            else:
                print("No matching knowledge found.")

        elif choice == "4":

            display(library.list_entries())

        elif choice == "5":

            try:
                entry_id = int(input("Entry ID: "))
            except ValueError:
                print("Invalid entry ID.")
                continue

            entries = library.list_entries(limit=1000)

            entry = next(
                (item for item in entries
                 if item["id"] == entry_id),
                None
            )

            if entry is None:
                print("Entry not found.")
                continue

            display(entry)

            print("\nVerify the explanation against its source.")
            print("Only approve knowledge you have reviewed.")

            decision = input(
                "Type APPROVE, REJECT or CANCEL: "
            ).strip()

            if decision in {"APPROVE", "REJECT"}:

                display(library.review_entry(
                    entry_id,
                    approved=(decision == "APPROVE"),
                    operator_enabled=True
                ))

            else:
                print("Review cancelled.")

        elif choice == "6":

            print("Knowledge console closed.")
            break

        else:

            print("Invalid selection.")


if __name__ == "__main__":
    main()
