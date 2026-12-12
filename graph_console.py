import json

from core.knowledge_graph import (
    KnowledgeGraph,
    RELATIONS
)


def display(data):

    print(json.dumps(data, indent=4))


def main():

    graph = KnowledgeGraph()

    while True:

        print("\n" + "=" * 55)
        print("AEGIS KNOWLEDGE GRAPH INTELLIGENCE")
        print("=" * 55)

        print("1. Graph intelligence status")
        print("2. Add reviewed relationship")
        print("3. Search knowledge")
        print("4. Explore connected concepts")
        print("5. Find relationship path")
        print("6. Generate logical inferences")
        print("7. Discover potential relationships")
        print("8. Detect contradictions")
        print("9. List concepts")
        print("10. Delete relationship")
        print("11. Exit")

        choice = input(
            "\nSelect option: "
        ).strip()

        try:

            if choice == "1":

                display(graph.status())

            elif choice == "2":

                print(
                    "Relationships:",
                    ", ".join(RELATIONS)
                )

                subject = input("Subject: ")
                relation = input("Relationship: ")
                target = input("Object: ")
                source = input("Source: ")

                confidence = float(
                    input("Confidence (0 to 1): ")
                )

                negative = input(
                    "Negative claim? (yes/no): "
                ).lower() == "yes"

                if input(
                    "Confirm reviewed claim? (yes/no): "
                ).lower() == "yes":

                    display(graph.add_relationship(
                        subject,
                        relation,
                        target,
                        source,
                        confidence,
                        negative,
                        operator_enabled=True
                    ))

            elif choice == "3":

                display(graph.search(
                    input("Search: ")
                ))

            elif choice == "4":

                display(graph.neighbors(
                    input("Concept: ")
                ))

            elif choice == "5":

                display(graph.find_path(
                    input("Starting concept: "),
                    input("Destination concept: ")
                ))

            elif choice == "6":

                display(graph.infer())

            elif choice == "7":

                display(
                    graph.discover_relationships()
                )

            elif choice == "8":

                display(graph.contradictions())

            elif choice == "9":

                display(graph.concepts())

            elif choice == "10":

                relationship_id = int(
                    input("Relationship ID: ")
                )

                if input(
                    "Confirm deletion? (yes/no): "
                ).lower() == "yes":

                    display(
                        graph.delete_relationship(
                            relationship_id,
                            operator_enabled=True
                        )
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
