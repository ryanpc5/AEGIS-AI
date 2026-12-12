from core.ethics import EthicsEngine
from core.reasoning import ReasoningEngine
from core.learning import LearningEngine


class AegisController:

    def __init__(self):

        self._ethics = EthicsEngine()
        self._reasoning = ReasoningEngine()
        self._learning = LearningEngine()

    def think(self, topic="General"):

        permission = self._ethics.authorize(
            "analyze_knowledge",
            {"topic": topic}
        )

        if not permission["allowed"]:
            return permission

        report = self._reasoning.think(topic)

        if self._ethics.is_shutdown():

            return {
                "status": "STOPPED",
                "message":
                    "Result withheld after shutdown"
            }

        return report

    def learn(self, topic=None):

        permission = self._ethics.authorize(
            "run_learning_cycle",
            {"topic": topic}
        )

        if not permission["allowed"]:
            return permission

        report = self._learning.learn(topic)

        if self._ethics.is_shutdown():

            return {
                "status": "STOPPED",
                "message":
                    "Result withheld after shutdown"
            }

        return report

    def status(self):

        return self._ethics.system_status()

    def stop(self):

        return self._ethics.emergency_shutdown()
