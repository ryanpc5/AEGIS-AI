import json
import os
import threading
from datetime import datetime, timezone
from uuid import uuid4
from config import DATA_DIR, KNOWLEDGE_FILE

LOCK = threading.RLock()


class Memory:

    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        with LOCK:
            if not KNOWLEDGE_FILE.exists():
                self.save([])

            elif not KNOWLEDGE_FILE.read_text().strip():
                self.save([])

    def load(self):
        with LOCK:
            with open(KNOWLEDGE_FILE, "r",
                      encoding="utf-8") as file:
                return json.load(file)

    def save(self, knowledge):
        with LOCK:
            temporary = KNOWLEDGE_FILE.with_suffix(".tmp")

            with open(temporary, "w",
                      encoding="utf-8") as file:
                json.dump(
                    knowledge,
                    file,
                    indent=4,
                    ensure_ascii=False
                )

            os.replace(temporary, KNOWLEDGE_FILE)

    def remember(self, topic, information,
                 source="user", confidence=0.5):

        with LOCK:
            knowledge = self.load()

            for item in knowledge:
                if (
                    item["topic"] == topic
                    and item["information"] == information
                ):
                    return item

            entry = {
                "id": str(uuid4()),
                "topic": topic,
                "information": information,
                "source": source,
                "confidence": max(
                    0.0, min(1.0, float(confidence))
                ),
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            knowledge.append(entry)
            self.save(knowledge)

            return entry

    def recall(self, topic):
        knowledge = self.load()

        return [
            item for item in knowledge
            if topic.lower() in item["topic"].lower()
        ]

    def count(self):
        return len(self.load())

    def forget(self, entry_id):
        with LOCK:
            knowledge = self.load()

            updated = [
                item for item in knowledge
                if item["id"] != entry_id
            ]

            self.save(updated)

            return len(updated) < len(knowledge)
