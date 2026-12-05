import logging

from app.core.exceptions import LLMProviderError
from app.integrations.llm.base import LLMProvider, LLMResponse, LLMTaskType
from app.integrations.llm.gemini import GeminiProvider
from app.integrations.llm.groq_client import GroqProvider

logger = logging.getLogger(__name__)


class LLMRouter:
    """Routes tasks to Groq or Gemini with automatic cross-provider fallback."""

    def __init__(
        self,
        gemini: LLMProvider | None = None,
        groq: LLMProvider | None = None,
    ) -> None:
        self.gemini = gemini or GeminiProvider()
        self.groq = groq or GroqProvider()

    def _ordered_providers(self, task_type: LLMTaskType) -> list[LLMProvider]:
        if task_type == LLMTaskType.FAST_TRIAGE:
            candidates = [self.groq, self.gemini]
        else:
            candidates = [self.gemini, self.groq]
        return [provider for provider in candidates if provider.is_configured()]

    async def generate(
        self,
        prompt: str,
        task_type: LLMTaskType = LLMTaskType.DEEP_ANALYSIS,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        providers = self._ordered_providers(task_type)
        if not providers:
            raise LLMProviderError(
                "No LLM providers are configured. Set GEMINI_API_KEY or GROQ_API_KEY."
            )

        last_error: Exception | None = None
        for provider in providers:
            try:
                return await provider.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    json_mode=json_mode,
                )
            except LLMProviderError as exc:
                logger.warning(
                    "Provider %s failed for task %s, trying fallback if available: %s",
                    provider.provider_name,
                    task_type,
                    exc,
                )
                last_error = exc

        raise LLMProviderError(f"All configured LLM providers failed: {last_error}")
