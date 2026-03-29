from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    text: str
    model: str
    tokens_used: int
    latency_ms: float


class LLMProvider(ABC):
    """Abstract base for all LLM providers."""

    @abstractmethod
    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        ...

    @abstractmethod
    async def validate_connection(self) -> bool:
        ...

    @abstractmethod
    def estimate_cost(self, prompt: str) -> float:
        """Estimate cost in USD for a single prompt completion."""
        ...
