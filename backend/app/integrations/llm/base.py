from abc import ABC, abstractmethod
from enum import StrEnum
from pydantic import BaseModel, Field


class LLMTaskType(StrEnum):
    """Task categories used to route requests to the optimal LLM provider."""

    FAST_TRIAGE = "fast_triage"
    DEEP_ANALYSIS = "deep_analysis"
    CONTENT_GENERATION = "content_generation"


class LLMResponse(BaseModel):
    """Normalized response returned by any LLM provider."""

    content: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    metadata: dict = Field(default_factory=dict)


class LLMProvider(ABC):
    """Abstract interface for hosted LLM providers (Gemini, Groq)."""

    provider_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when the provider has valid credentials configured."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        """Generate a completion for the given prompt."""
