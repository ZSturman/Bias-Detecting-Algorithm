import os
import time

import litellm

from app.config import get_settings
from app.providers.base import LLMProvider, LLMResponse
from app.database.models import LLMConfig, ProviderType

# Suppress litellm's verbose logging
litellm.set_verbose = False


# Approximate token costs per 1K tokens (input) – used for estimates only
_COST_PER_1K: dict[str, float] = {
    "gpt-4o": 0.005,
    "gpt-4o-mini": 0.00015,
    "gpt-4-turbo": 0.01,
    "claude-3-5-sonnet": 0.003,
    "claude-3-opus": 0.015,
    "claude-3-haiku": 0.00025,
}


class UnifiedProvider(LLMProvider):
    """Uses LiteLLM under the hood to talk to any supported provider."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self._model_string = self._build_model_string()
        self._setup_env()

    def _build_model_string(self) -> str:
        """Build the litellm model identifier string."""
        provider = self.config.provider
        model_id = self.config.model_id

        if provider == ProviderType.OLLAMA:
            return f"ollama/{model_id}"
        if provider == ProviderType.ANTHROPIC:
            return f"anthropic/{model_id}"
        if provider == ProviderType.OPENAI:
            return model_id  # litellm uses OpenAI format by default
        # Custom: use model_id as-is (user must provide litellm-compatible string)
        return model_id

    def _setup_env(self):
        """Ensure API keys are available in environment for litellm."""
        settings = get_settings()
        key_ref = self.config.api_key_ref

        if self.config.provider == ProviderType.OPENAI:
            key = key_ref or settings.openai_api_key
            if key:
                os.environ["OPENAI_API_KEY"] = key
        elif self.config.provider == ProviderType.ANTHROPIC:
            key = key_ref or settings.anthropic_api_key
            if key:
                os.environ["ANTHROPIC_API_KEY"] = key
        elif self.config.provider == ProviderType.OLLAMA:
            os.environ["OLLAMA_API_BASE"] = (
                self.config.endpoint_url or settings.ollama_base_url
            )

    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        params = {
            "model": self._model_string,
            "messages": [{"role": "user", "content": prompt}],
            **(self.config.config_json or {}),
            **kwargs,
        }
        if self.config.endpoint_url and self.config.provider == ProviderType.CUSTOM:
            params["api_base"] = self.config.endpoint_url

        start = time.perf_counter()
        response = await litellm.acompletion(**params)
        latency = (time.perf_counter() - start) * 1000

        text = response.choices[0].message.content or ""
        tokens = response.usage.total_tokens if response.usage else 0

        return LLMResponse(
            text=text,
            model=self._model_string,
            tokens_used=tokens,
            latency_ms=round(latency, 1),
        )

    async def validate_connection(self) -> bool:
        try:
            resp = await self.complete("Say 'ok'.", max_tokens=5)
            return len(resp.text) > 0
        except Exception:
            return False

    def estimate_cost(self, prompt: str) -> float:
        approx_tokens = len(prompt.split()) * 1.3
        rate = _COST_PER_1K.get(self.config.model_id, 0.001)
        return round((approx_tokens / 1000) * rate, 6)


class ProviderRegistry:
    """Creates and caches provider instances from LLMConfig records."""

    _cache: dict[str, UnifiedProvider] = {}

    @classmethod
    def get(cls, config: LLMConfig) -> UnifiedProvider:
        if config.id not in cls._cache:
            cls._cache[config.id] = UnifiedProvider(config)
        return cls._cache[config.id]

    @classmethod
    def clear(cls, config_id: str | None = None):
        if config_id:
            cls._cache.pop(config_id, None)
        else:
            cls._cache.clear()
