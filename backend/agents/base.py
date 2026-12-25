from typing import Any

class BaseAgent:
    name = "Base Agent"
    def run(self, payload: dict[str, Any], learner: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
