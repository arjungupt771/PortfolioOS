import pytest

from app.core.exceptions import LLMProviderError
from app.integrations.llm.base import LLMProvider, LLMResponse, LLMTaskType
from app.integrations.llm.router import LLMRouter


class FakeProvider(LLMProvider):
    def __init__(self, name: str, configured: bool = True, should_fail: bool = False) -> None:
        self.provider_name = name
        self._configured = configured
        self._should_fail = should_fail

    def is_configured(self) -> bool:
        return self._configured

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> LLMResponse:
        if self._should_fail:
            raise LLMProviderError(f"{self.provider_name} failed")
        return LLMResponse(
            content=f"response-from-{self.provider_name}",
            provider=self.provider_name,
            model="fake-model",
        )


async def test_fast_triage_prefers_groq():
    router = LLMRouter(gemini=FakeProvider("gemini"), groq=FakeProvider("groq"))
    res = await router.generate("classify this", task_type=LLMTaskType.FAST_TRIAGE)
    assert res.provider == "groq"


async def test_deep_analysis_prefers_gemini():
    router = LLMRouter(gemini=FakeProvider("gemini"), groq=FakeProvider("groq"))
    res = await router.generate("analyze repo", task_type=LLMTaskType.DEEP_ANALYSIS)
    assert res.provider == "gemini"


async def test_fallback_when_primary_provider_fails():
    router = LLMRouter(
        gemini=FakeProvider("gemini", should_fail=True),
        groq=FakeProvider("groq"),
    )
    res = await router.generate("analyze repo", task_type=LLMTaskType.DEEP_ANALYSIS)
    assert res.provider == "groq"


async def test_raises_when_no_provider_configured():
    router = LLMRouter(
        gemini=FakeProvider("gemini", configured=False),
        groq=FakeProvider("groq", configured=False),
    )
    with pytest.raises(LLMProviderError, match="No LLM providers are configured"):
        await router.generate("hello")
