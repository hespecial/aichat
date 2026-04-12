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
        raise NotImplementedError

    async def chat_stream(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> AsyncIterator[str]:
        raise NotImplementedError
