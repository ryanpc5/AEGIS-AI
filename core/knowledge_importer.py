import json
from pathlib import Path

from core.knowledge_library import KnowledgeLibrary


class KnowledgeImporter:

    def __init__(self, library=None):

        self.library = library or KnowledgeLibrary()

    def import_file(
        self,
        filename,
        operator_enabled=False
    ):

        if self.library.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if operator_enabled is not True:
            return {"status": "APPROVAL_REQUIRED"}

        path = Path(filename)

        if not path.is_file():
            return {"status": "FILE_NOT_FOUND"}

        if path.stat().st_size > 5000000:
            return {"status": "FILE_TOO_LARGE"}

        try:
            entries = json.loads(
                path.read_text(encoding="utf-8")
            )

        except (ValueError, OSError):
            return {"status": "INVALID_FILE"}

        if (
            not isinstance(entries, list)
            or not 1 <= len(entries) <= 1000
        ):
            return {"status": "INVALID_DATASET"}

        results = []

        for entry in entries:

            if self.library.ethics.is_shutdown():
                break

            result = self.library.add_entry(
                entry,
                operator_enabled=True
            )

            results.append(result)

        return {
            "status": (
                "STOPPED"
                if self.library.ethics.is_shutdown()
                else "IMPORT_COMPLETED"
            ),
            "submitted": len(entries),
            "processed": len(results),
            "stored": sum(
                r["status"] == "STORED"
                for r in results
            ),
            "duplicates": sum(
                r["status"] == "DUPLICATE"
                for r in results
            ),
            "other": sum(
                r["status"] not in {
                    "STORED", "DUPLICATE"
                }
                for r in results
            ),
            "results": results
        }
