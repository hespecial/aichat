from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.llm.config import LLMConfig


class LLMError(Exception):
    """LLM 调用异常"""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class LLMClient:
    def __init__(self, config: LLMConfig):
        self._config = config
        self._client = AsyncOpenAI(
            base_url=config.base_url,
            api_key=config.api_key,
        )

    async def chat(self, messages: list[dict]) -> str:
        """非流式调用，返回完整回复文本。"""
        try:
            response = await self._client.chat.completions.create(
                model=self._config.model,
                messages=messages,
                stream=False,
                max_tokens=self._config.max_tokens,
                temperature=self._config.temperature,
            )
            return response.choices[0].message.content
        except Exception as e:
            raise self._handle_error(e) from e

    async def chat_stream(self, messages: list[dict]) -> AsyncIterator[str]:
        """流式调用，逐 chunk yield 文本片段。"""
        try:
            stream = await self._client.chat.completions.create(
                model=self._config.model,
                messages=messages,
                stream=True,
                max_tokens=self._config.max_tokens,
                temperature=self._config.temperature,
            )
            async for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
        except Exception as e:
            raise self._handle_error(e) from e

    @staticmethod
    def _handle_error(e: Exception) -> LLMError:
        from openai import APIConnectionError, APITimeoutError, AuthenticationError, RateLimitError

        if isinstance(e, (RateLimitError, APITimeoutError)):
            return LLMError(str(e), retryable=True)
        if isinstance(e, AuthenticationError):
            return LLMError(str(e), retryable=False)
        if isinstance(e, APIConnectionError):
            return LLMError(str(e), retryable=True)
        return LLMError(str(e), retryable=False)
