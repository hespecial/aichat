from collections.abc import AsyncIterator
from dataclasses import dataclass

from openai import AsyncOpenAI

from app.llm.config import LLMConfig


@dataclass
class TextChunk:
    """LLM 文本输出片段。"""
    content: str


@dataclass
class ToolCallInfo:
    """LLM 工具调用指令。"""
    id: str
    name: str
    arguments: str  # JSON 字符串


StreamEvent = TextChunk | ToolCallInfo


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

    async def chat_stream(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        """流式调用，yield StreamEvent（TextChunk 或 ToolCallInfo）。"""
        try:
            kwargs: dict = {
                "model": self._config.model,
                "messages": messages,
                "stream": True,
                "max_tokens": self._config.max_tokens,
                "temperature": self._config.temperature,
            }
            if tools:
                kwargs["tools"] = tools

            stream = await self._client.chat.completions.create(**kwargs)

            # 累积 tool_call 分片
            tool_calls_acc: dict[int, dict] = {}

            async for chunk in stream:
                delta = chunk.choices[0].delta

                # 处理文本内容
                if delta.content:
                    yield TextChunk(content=delta.content)

                # 处理 tool_call 分片
                if delta.tool_calls:
                    for tc_delta in delta.tool_calls:
                        idx = tc_delta.index
                        if idx not in tool_calls_acc:
                            tool_calls_acc[idx] = {
                                "id": "",
                                "name": "",
                                "arguments": "",
                            }
                        if tc_delta.id:
                            tool_calls_acc[idx]["id"] = tc_delta.id
                        if tc_delta.function:
                            if tc_delta.function.name:
                                tool_calls_acc[idx]["name"] += tc_delta.function.name
                            if tc_delta.function.arguments:
                                tool_calls_acc[idx]["arguments"] += tc_delta.function.arguments

            # 流结束后 yield 完整的 tool_calls
            for idx in sorted(tool_calls_acc):
                tc = tool_calls_acc[idx]
                yield ToolCallInfo(
                    id=tc["id"],
                    name=tc["name"],
                    arguments=tc["arguments"],
                )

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
