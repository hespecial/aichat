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

    def _build_messages(
        self,
        system_prompt: str,
        history: list[dict],
        user_message: str,
    ) -> list[dict]:
        truncated = history[-self._config.max_history :]
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(truncated)
        messages.append({"role": "user", "content": user_message})
        return messages

    async def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> str:
        formatted = self._build_messages(system_prompt, messages, user_message)
        try:
            response = await self._client.chat.completions.create(
                model=self._config.model,
                messages=formatted,
                stream=False,
                max_tokens=self._config.max_tokens,
                temperature=self._config.temperature,
            )
            return response.choices[0].message.content
        except Exception as e:
            raise self._handle_error(e) from e

    async def chat_stream(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> AsyncIterator[str]:
        formatted = self._build_messages(system_prompt, messages, user_message)
        try:
            stream = await self._client.chat.completions.create(
                model=self._config.model,
                messages=formatted,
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
