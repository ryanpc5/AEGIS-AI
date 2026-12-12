import json
import os
import threading

from pathlib import Path
from datetime import datetime, timezone

from config import DATA_DIR
from core.tokenizer import Tokenizer
from core.ethics import EthicsEngine

VOCABULARY_FILE = DATA_DIR / "language_vocabulary.json"

MAX_VOCABULARY = 20000

LOCK = threading.RLock()


class Vocabulary:

    def __init__(self):

        self.path = Path(VOCABULARY_FILE)
        self.tokenizer = Tokenizer()
        self.ethics = EthicsEngine()

    def load(self):

        with LOCK:

            if not self.path.exists():
                return {}

            data = json.loads(
                self.path.read_text(
                    encoding="utf-8"
                )
            )

            if not isinstance(data, dict):
                raise ValueError(
                    "Invalid vocabulary storage"
                )

            return data

    def save(self, vocabulary):

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary = self.path.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(
                vocabulary,
                indent=2,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        os.replace(temporary, self.path)

    def learn(self, text, operator_enabled=False):

        if operator_enabled is not True:
            return {
                "status": "AUTHORIZATION_REQUIRED"
            }

        if self.ethics.is_shutdown():
            return {"status": "STOPPED"}

        if self.ethics.detect_private_information(text):
            return {"status": "PRIVATE_INFORMATION"}

        words = self.tokenizer.keywords(text)

        with LOCK:

            vocabulary = self.load()

            added = 0
            updated = 0

            timestamp = datetime.now(
                timezone.utc
            ).isoformat()

            for word in words:

                if not word.isalpha():
                    continue

                if len(word) > 50:
                    continue

                if word in vocabulary:

                    vocabulary[word]["frequency"] += 1
                    vocabulary[word]["last_seen"] = timestamp

                    updated += 1

                elif len(vocabulary) < MAX_VOCABULARY:

                    vocabulary[word] = {
                        "frequency": 1,
                        "first_seen": timestamp,
                        "last_seen": timestamp
                    }

                    added += 1

            if self.ethics.is_shutdown():
                return {"status": "STOPPED"}

            self.save(vocabulary)

            return {
                "status": "LEARNED",
                "new_words": added,
                "updated_words": updated,
                "vocabulary_size": len(vocabulary)
            }

    def lookup(self, word):

        return self.load().get(
            self.tokenizer.canonical_word(
                word.lower()
            )
        )

    def status(self):

        vocabulary = self.load()

        ranked = sorted(
            vocabulary.items(),
            key=lambda item: item[1]["frequency"],
            reverse=True
        )

        return {
            "vocabulary_size": len(vocabulary),
            "maximum_vocabulary": MAX_VOCABULARY,
            "total_word_occurrences": sum(
                item["frequency"]
                for item in vocabulary.values()
            ),
            "most_frequent_words": [
                {
                    "word": word,
                    "frequency": details["frequency"]
                }
                for word, details in ranked[:20]
            ]
        }
