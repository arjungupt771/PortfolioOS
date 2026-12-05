from groq import AsyncGroq

from app.config import get_settings
from app.core.exceptions import LLMProviderError
from app.integrations.llm.base import LLMProvider, LLMResponse


class GroqProvider(LLMProvider):
    """Groq API provider for low-latency triage, classification, and routing."""

    provider_name = "groq"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.groq_api_key
        self.model = model or settings.groq_model

    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        if not self.is_configured():
            raise LLMProviderError("GROQ_API_KEY is not configured.")

        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            client = AsyncGroq(api_key=self.api_key)
            kwargs: dict = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            response = await client.chat.completions.create(**kwargs)
            choice = response.choices[0].message.content or ""
            usage = response.usage
            return LLMResponse(
                content=choice,
                provider=self.provider_name,
                model=self.model,
                prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
                completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            )
        except Exception as exc:
            raise LLMProviderError(f"Groq API request failed: {exc}") from exc
