import json

from config import NAME, MISSION, RESEARCH_TOPICS
from core.memory import Memory
from core.reasoning import ReasoningEngine
from core.learning import LearningEngine
from core.ethics import EthicsEngine
from core.semantics import SemanticEngine
from core.tokenizer import Tokenizer


class LanguageIntelligence:

    def __init__(self):

        self.memory = Memory()
        self.reasoning = ReasoningEngine()
        self.learning = LearningEngine()
        self.ethics = EthicsEngine()
        self.semantics = SemanticEngine()
        self.tokenizer = Tokenizer()

    def retrieve(self, message, topic, limit=5):

        keywords = set(
            self.tokenizer.keywords(message)
        )

        results = []

        for entry in self.memory.recall(topic):

            information = str(
                entry.get("information", "")
            )[:1500]

            try:

                structured = json.loads(information)

                if (
                    isinstance(structured, dict)
                    and structured.get("type") == "fact"
                ):

                    information = (
                        str(structured.get("subject", ""))
                        + " "
                        + str(structured.get("relation", ""))
                        + " "
                        + str(structured.get("object", ""))
                    )

                    if structured.get("negative"):
                        information = "Negated claim: " + information

            except (ValueError, TypeError):
                pass

            if self.ethics.detect_private_information(
                information
            ):
                continue

            words = set(
                self.tokenizer.keywords(information)
            )

            overlap = len(
                keywords.intersection(words)
            )

            confidence = float(
                entry.get("confidence", 0.0)
            )

            results.append({
                "information": information,
                "source": self.ethics.redact_private_information(
                    str(entry.get("source", "Unknown"))
                ),
                "confidence": confidence,
                "relevance": overlap,
                "verified": False
            })

        results.sort(
            key=lambda item: (
                item["relevance"],
                item["confidence"]
            ),
            reverse=True
        )

        return results[:limit]

    def knowledge_response(self, message, topic):

        observations = self.retrieve(
            message, topic
        )

        if not observations:

            return (
                f"I currently have insufficient stored "
                f"knowledge about {topic}. "
                "Further reviewed research is needed.",
                []
            )

        lines = [
            f"My stored knowledge about {topic} includes:"
        ]

        for index, entry in enumerate(
            observations, start=1
        ):

            lines.append(
                f"{index}. {entry['information']}"
            )

            lines.append(
                f"Source: {entry['source']} | "
                f"Stored confidence: "
                f"{entry['confidence']:.2f}"
            )

        lines.append(
            "These are stored observations, "
            "not independently verified facts."
        )

        return "\n".join(lines), observations

    def respond(self, message, previous_topic=None):

        from core.retrieval_language import RetrievalLanguage

        original = self._respond_original(
            message, previous_topic
        )

        if original.get("status") != "RESPONDED":
            return original

        return RetrievalLanguage().enhance(
            message, original
        )

    def _respond_original(self, message, previous_topic=None):

        if self.ethics.is_shutdown():

            return {
                "status": "STOPPED",
                "response":
                    "AEGIS intelligence is shut down."
            }

        if not isinstance(message, str):

            return {
                "status": "INVALID_MESSAGE"
            }

        message = message.strip()

        if not 1 <= len(message) <= 500:

            return {
                "status": "INVALID_MESSAGE",
                "response":
                    "Enter between 1 and 500 characters."
            }

        if self.ethics.detect_private_information(
            message
        ):

            return {
                "status": "PRIVATE_INFORMATION",
                "response":
                    "Please remove private information."
            }

        permission = self.ethics.authorize(
            "analyze_knowledge",
            {"operation": "language_analysis"}
        )

        if not permission["allowed"]:
            return permission

        analysis = self.semantics.analyze(
            message,
            previous_topic
        )

        intent = analysis["intent"]
        topic = analysis["topic"]

        evidence = []
        reasoning = None

        if intent == "greeting":

            response = (
                "Hello. I am AEGIS AI. "
                "What would you like to investigate?"
            )

        elif intent == "identity":

            response = (
                "I am AEGIS AI, an experimental "
                "intelligence system using original "
                "Python reasoning and learning algorithms. "
                "I do not have established consciousness."
            )

        elif intent == "mission":

            response = MISSION

        elif intent == "system_status":

            response = (
                f"Stored observations: "
                f"{self.memory.count()}. "
                "My available capabilities include "
                "symbolic reasoning, controlled research, "
                "neural learning and language analysis."
            )

        elif intent == "farewell":

            response = (
                "Goodbye. I am available when "
                "you return."
            )

        elif analysis["ambiguous"]:

            candidates = ", ".join(
                item["topic"]
                for item in analysis[
                    "candidate_topics"
                ][:3]
            )

            response = (
                "Your message may concern multiple "
                f"research domains: {candidates}. "
                "Please specify which domain "
                "you want to investigate."
            )

        elif intent == "research_request":

            if topic:

                response = (
                    f"I identified {topic} as a "
                    "possible research objective. "
                    "Use the Internet Research dashboard "
                    "to review and authorize research. "
                    "No internet request has been made."
                )

            else:

                response = (
                    "Please specify the research topic. "
                    "No internet request has been made."
                )

        elif topic:

            response, evidence = (
                self.knowledge_response(
                    message, topic
                )
            )

            reasoning = self.reasoning.analyze(
                topic
            )

            conflicts = len(
                reasoning.get("contradictions", [])
            )

            if conflicts:

                response += (
                    f"\nReasoning identified {conflicts} "
                    "potential contradictions in its "
                    "analyzed knowledge. These may "
                    "include other research domains."
                )

            if intent == "comparison":

                response += (
                    "\nI cannot yet reliably compare "
                    "individual entities or determine "
                    "which option is superior."
                )

        else:

            response = (
                "I could not reliably determine the "
                "subject of your message. "
                "Try specifying one of my research "
                "domains: "
                + ", ".join(RESEARCH_TOPICS)
                + "."
            )

        if self.ethics.is_shutdown():

            return {
                "status": "STOPPED"
            }

        return {
            "status": "RESPONDED",
            "system": NAME,
            "response": response,
            "intent": intent,
            "topic": topic,
            "context_used": analysis["context_used"],
            "analysis": analysis,
            "evidence": evidence,
            "reasoning": reasoning,
            "external_ai_used": False,
            "network_access_performed": False,
            "automatic_action": False
        }
