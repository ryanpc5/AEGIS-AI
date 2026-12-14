from core.semantic_vocabulary import EXPANDED_TOPICS, TOPIC_PHRASES
from core.tokenizer import Tokenizer

INTENTS = (
    "greeting",
    "identity",
    "mission",
    "knowledge_question",
    "explanation",
    "comparison",
    "research_request",
    "system_status",
    "follow_up",
    "farewell",
    "unknown"
)

TOPIC_WORDS = {
    "Human health": {
        "health", "medicine", "medical",
        "disease", "cancer", "hospital",
        "nutrition", "brain", "body",
        "treatment", "wellness", "doctor"
    },

    "Clean energy": {
        "energy", "electricity", "solar",
        "wind", "renewable", "power",
        "battery", "hydrogen", "generator",
        "fusion", "electric", "geothermal"
    },

    "Food security": {
        "food", "agriculture", "crop",
        "farm", "farming", "hunger",
        "plant", "harvest", "soil"
    },

    "Clean water": {
        "water", "filtration", "purification",
        "drinking", "sanitation", "freshwater"
    },

    "Education": {
        "education", "school", "student",
        "teacher", "learn", "literacy",
        "classroom", "teaching"
    },

    "Environmental protection": {
        "environment", "pollution", "climate",
        "recycling", "forest", "ecosystem",
        "conservation", "plastic", "emissions"
    },

    "Scientific advancement": {
        "science", "scientific", "physics",
        "chemistry", "discovery", "space",
        "technology", "experiment",
        "mathematics", "scientist"
    },

    "Disaster prevention": {
        "disaster", "earthquake", "hurricane",
        "flood", "wildfire", "emergency",
        "preparedness", "tsunami"
    },

    "Human cooperation": {
        "cooperation", "peace", "humanity",
        "conflict", "society", "community",
        "collaboration", "humanitarian"
    }
}

INTENT_PHRASES = {
    "greeting": (
        "hello", "hi", "hey",
        "good morning", "good evening"
    ),

    "identity": (
        "who are you",
        "what are you",
        "your name",
        "what is aegis"
    ),

    "mission": (
        "your mission",
        "your purpose",
        "your goal",
        "why do you exist"
    ),

    "system_status": (
        "system status",
        "how much have you learned",
        "your progress",
        "your capabilities"
    ),

    "research_request": (
        "research",
        "investigate",
        "look up",
        "find information"
    ),

    "comparison": (
        "compare",
        "difference between",
        "versus",
        "which is better"
    ),

    "explanation": (
        "explain",
        "how does",
        "how do",
        "why does",
        "why is"
    ),

    "follow_up": (
        "tell me more",
        "what else",
        "continue",
        "explain further",
        "more information"
    ),

    "knowledge_question": (
        "what",
        "how",
        "why",
        "tell me about",
        "what do you know"
    ),

    "farewell": (
        "goodbye", "bye", "see you"
    )
}


class SemanticEngine:

    def __init__(self):

        self.tokenizer = Tokenizer()

    def contains_phrase(self, text, phrase):

        return (
            " " + phrase + " "
            in " " + text + " "
        )

    def identify_intent(self, text):

        tokens = self.tokenizer.tokenize(text)
        normalized = " ".join(tokens)

        for intent, phrases in INTENT_PHRASES.items():

            for phrase in phrases:

                if self.contains_phrase(
                    normalized, phrase
                ):

                    if intent in {
                        "greeting", "farewell"
                    } and len(tokens) > 5:
                        continue

                    return {
                        "intent": intent,
                        "matched_phrase": phrase,
                        "method": "symbolic_rules"
                    }

        return {
            "intent": "unknown",
            "matched_phrase": None,
            "method": "symbolic_rules"
        }

    def identify_topics(self, text):

        tokens = self.tokenizer.tokenize(text)
        keywords = set(self.tokenizer.keywords(text))
        keywords.update(tokens)

        normalized = " ".join(tokens)

        expanded = set(keywords)

        for word in keywords:

            if len(word) > 4 and word.endswith("ies"):
                expanded.add(word[:-3] + "y")

            if len(word) > 4 and word.endswith("es"):
                expanded.add(word[:-2])

            if len(word) > 3 and word.endswith("s"):
                expanded.add(word[:-1])

        results = []

        for topic, original_words in TOPIC_WORDS.items():

            vocabulary = (
                original_words
                | EXPANDED_TOPICS.get(topic, set())
            )

            matches = expanded.intersection(vocabulary)

            phrases = [
                phrase
                for phrase in TOPIC_PHRASES.get(topic, ())
                if self.contains_phrase(normalized, phrase)
            ]

            score = len(matches) + 5 * len(phrases)

            if score:

                results.append({
                    "topic": topic,
                    "score": score,
                    "matched_words": sorted(matches),
                    "matched_phrases": phrases
                })

        return sorted(
            results,
            key=lambda item: item["score"],
            reverse=True
        )

    def analyze(self, text, previous_topic=None):

        language = self.tokenizer.analyze(text)
        intent = self.identify_intent(text)
        topics = self.identify_topics(text)

        selected_topic = None
        context_used = False
        ambiguous = False

        if topics:

            if (
                len(topics) > 1
                and topics[0]["score"]
                == topics[1]["score"]
            ):
                ambiguous = True

            else:
                selected_topic = topics[0]["topic"]

        elif (
            intent["intent"] == "follow_up"
            and previous_topic in TOPIC_WORDS
        ):

            selected_topic = previous_topic
            context_used = True

        return {
            "language": language,
            "intent": intent["intent"],
            "intent_details": intent,
            "topic": selected_topic,
            "candidate_topics": topics,
            "ambiguous": ambiguous,
            "context_used": context_used
        }
