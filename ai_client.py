from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Iterable, List, Literal

from anthropic import APIError as AnthropicAPIError, AsyncAnthropic, RateLimitError as AnthropicRateLimit
from openai import APIError as OpenAIAPIError, AsyncOpenAI, RateLimitError as OpenAIRateLimit

from memory import Message

logger = logging.getLogger(__name__)

RETRYABLE_OPENAI = (OpenAIRateLimit, OpenAIAPIError, asyncio.TimeoutError)
RETRYABLE_ANTHROPIC = (AnthropicRateLimit, AnthropicAPIError, asyncio.TimeoutError)


class AIError(RuntimeError):
    """Raised when the provider cannot fulfil the request after retries."""


class AIClient(ABC):
    timeout_seconds: float = 30.0
    max_attempts: int = 3

    @abstractmethod
    async def chat(self, messages: List[Message], system_prompt: str) -> str: ...

    async def _retry(self, fn, retryable):
        delay = 1.0
        for attempt in range(1, self.max_attempts + 1):
            try:
                return await asyncio.wait_for(fn(), timeout=self.timeout_seconds)
            except retryable as exc:
                if attempt == self.max_attempts:
                    raise AIError(f"provider failed after {attempt} attempts: {exc}") from exc
                logger.warning("AI call attempt %s/%s failed: %s; retrying in %.1fs",
                               attempt, self.max_attempts, exc, delay)
                await asyncio.sleep(delay)
                delay *= 2


class OpenAIClient(AIClient):
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def chat(self, messages: List[Message], system_prompt: str) -> str:
        payload = [{"role": "system", "content": system_prompt}, *(
            {"role": m.role, "content": m.content} for m in messages
        )]

        async def _call():
            r = await self._client.chat.completions.create(model=self._model, messages=payload)
            return r.choices[0].message.content or ""

        return await self._retry(_call, RETRYABLE_OPENAI)


class AnthropicClient(AIClient):
    def __init__(self, api_key: str, model: str) -> None:
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def chat(self, messages: List[Message], system_prompt: str) -> str:
        payload = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]

        async def _call():
            r = await self._client.messages.create(
                model=self._model,
                system=system_prompt,
                max_tokens=1024,
                messages=payload,
            )
            return "".join(block.text for block in r.content if getattr(block, "type", None) == "text")

        return await self._retry(_call, RETRYABLE_ANTHROPIC)


def create_ai_client(provider: Literal["openai", "anthropic"], *, openai_api_key: str | None,
                     anthropic_api_key: str | None, openai_model: str, anthropic_model: str) -> AIClient:
    if provider == "openai":
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for provider=openai")
        return OpenAIClient(openai_api_key, openai_model)
    if provider == "anthropic":
        if not anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for provider=anthropic")
        return AnthropicClient(anthropic_api_key, anthropic_model)
    raise ValueError(f"unknown provider: {provider!r}")
