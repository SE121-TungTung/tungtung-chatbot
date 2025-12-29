from abc import ABC, abstractmethod

class LLMProvider(ABC):
    @abstractmethod
    def generate_response(self, context: str, question: str, history: list = None, user_role: str = "general") -> str:
        pass