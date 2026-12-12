from core.language import LanguageIntelligence
from core.conversation_memory import ConversationMemory


class MemoryLanguage:

    def __init__(self):

        self.language = LanguageIntelligence()
        self.memory = ConversationMemory()

    def respond(
        self,
        message,
        previous_topic=None
    ):

        result = self.language.respond(
            message,
            previous_topic
        )

        if result.get("status") != "RESPONDED":
            return result

        normalized = " ".join(
            message.lower().split()
        )

        preference_requests = (
            "what are my preferences",
            "what are my interests",
            "what research interests have i shared",
            "what preferences have i shared"
        )

        memory_requests = (
            "what do you remember",
            "what have i told you",
            "show my memories",
            "recall our previous conversations"
        )

        if any(
            phrase in normalized
            for phrase in preference_requests
        ):

            memories = self.memory.list_memories(
                category="preference",
                limit=10
            )

            result["response"] = (
                "Your reviewed saved preferences:"
                if memories
                else "No preferences have been saved."
            )

        elif any(
            phrase in normalized
            for phrase in memory_requests
        ):

            memories = self.memory.list_memories(
                limit=10
            )

            result["response"] = (
                "Here are your recent reviewed memories:"
                if memories
                else "No conversational memories have been saved."
            )

        elif result.get("intent") in {
            "greeting",
            "identity",
            "mission",
            "farewell",
            "system_status"
        }:

            memories = []

        else:

            query = message

            if result.get("context_used"):
                query += " " + str(
                    result.get("topic", "")
                )

            memories = self.memory.recall(
                query[:500],
                limit=3
            )

            if memories:

                result["response"] += (
                    "\n\nRelevant reviewed memories:"
                )

        for item in memories:

            result["response"] += (
                "\n- " + item["content"]
                + " [" + item["category"] + "]"
            )

        if memories:

            result["response"] += (
                "\n\nThese are previously saved records, "
                "not independently verified facts."
            )

        if self.language.ethics.is_shutdown():

            return {
                "status": "STOPPED"
            }

        result.update({
            "recalled_memories": memories,
            "long_term_memory_used": bool(memories),
            "automatic_memory_storage": False
        })

        return result
