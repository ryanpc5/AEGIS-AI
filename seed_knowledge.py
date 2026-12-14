import json

from core.knowledge_importer import KnowledgeImporter


def main():

    print("AEGIS FOUNDATIONAL KNOWLEDGE IMPORT")
    print("Entries will require individual review.")

    confirmation = input(
        "Type IMPORT to authorize: "
    ).strip()

    if confirmation != "IMPORT":
        print("Import cancelled.")
        return

    importer = KnowledgeImporter()

    result = importer.import_file(
        "knowledge_sources/foundational_knowledge.json",
        operator_enabled=True
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
