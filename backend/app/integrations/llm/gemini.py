from google import genai
from google.genai import types

from app.config import get_settings
from app.core.exceptions import LLMProviderError
from app.integrations.llm.base import LLMProvider, LLMResponse


class GeminiProvider(LLMProvider):
    """Google Gemini API provider for deep analysis and structured content generation."""

    provider_name = "gemini"

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.gemini_api_key
        self.model = model or settings.gemini_model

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
            raise LLMProviderError("GEMINI_API_KEY is not configured.")

        try:
            client = genai.Client(api_key=self.api_key)
            config = types.GenerateContentConfig(
                temperature=temperature,
                system_instruction=system_prompt,
                response_mime_type="application/json" if json_mode else "text/plain",
            )
            response = await client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )
            usage = getattr(response, "usage_metadata", None)
            return LLMResponse(
                content=response.text or "",
                provider=self.provider_name,
                model=self.model,
                prompt_tokens=getattr(usage, "prompt_token_count", 0) or 0,
                completion_tokens=getattr(usage, "candidates_token_count", 0) or 0,
            )
        except Exception as exc:
            raise LLMProviderError(f"Gemini API request failed: {exc}") from exc
