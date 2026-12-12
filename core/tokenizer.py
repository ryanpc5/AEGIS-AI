import re
import unicodedata

MAX_MESSAGE_LENGTH = 2000
MAX_TOKENS = 256

STOP_WORDS = frozenset({
    "a", "an", "the", "is", "are", "was",
    "were", "be", "been", "being", "of",
    "to", "for", "in", "on", "at", "by",
    "with", "from", "as", "and", "or",
    "it", "its", "this", "that", "these",
    "those", "me", "my", "your", "you",
    "we", "our", "they", "their"
})

WORD_FORMS = {
    "children": "child",
    "people": "person",
    "humans": "human",
    "plants": "plant",
    "animals": "animal",
    "sources": "source",
    "energies": "energy",
    "technologies": "technology",
    "scientists": "scientist",
    "discoveries": "discovery",
    "diseases": "disease",
    "medicines": "medicine",
    "questions": "question",
    "answers": "answer",
    "learning": "learn",
    "learned": "learn",
    "researching": "research",
    "researched": "research",
    "studying": "study",
    "studied": "study",
    "improving": "improve",
    "improved": "improve",
    "producing": "produce",
    "produced": "produce"
}


class Tokenizer:

    def normalize(self, text):

        if not isinstance(text, str):
            raise TypeError("Message must be text")

        if len(text) > MAX_MESSAGE_LENGTH:
            raise ValueError("Message is too long")

        text = unicodedata.normalize(
            "NFKC", text
        ).lower()

        text = text.replace("’", "'")

        contractions = {
            "what's": "what is",
            "who's": "who is",
            "it's": "it is",
            "can't": "cannot",
            "don't": "do not",
            "doesn't": "does not",
            "isn't": "is not",
            "aren't": "are not",
            "i'm": "i am",
            "you're": "you are"
        }

        for original, replacement in contractions.items():

            text = re.sub(
                r"\b" + re.escape(original) + r"\b",
                replacement,
                text
            )

        return re.sub(r"\s+", " ", text).strip()

    def tokenize(self, text):

        normalized = self.normalize(text)

        tokens = re.findall(
            r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?",
            normalized
        )

        return tokens[:MAX_TOKENS]

    def canonical_word(self, word):

        return WORD_FORMS.get(word, word)

    def keywords(self, text):

        return [
            self.canonical_word(word)
            for word in self.tokenize(text)
            if word not in STOP_WORDS
        ]

    def analyze(self, text):

        normalized = self.normalize(text)
        tokens = self.tokenize(text)

        return {
            "normalized": normalized,
            "tokens": tokens,
            "keywords": self.keywords(text),
            "word_count": len(tokens),
            "question": (
                normalized.endswith("?")
                or bool(tokens and tokens[0] in {
                    "what", "why", "how", "when",
                    "where", "who", "which",
                    "can", "could", "does", "do"
                })
            ),
            "negation": any(
                word in {
                    "not", "never", "cannot", "no"
                }
                for word in tokens
            )
        }
