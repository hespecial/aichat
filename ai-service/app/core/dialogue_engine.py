from collections.abc import AsyncIterator

from app.core.prompt_builder import build_messages
from app.llm.client import LLMClient


class DialogueEngine:
    """对话编排引擎：拼装消息 + 调用 LLM 流式输出。"""

    def __init__(self, llm_client: LLMClient):
        self._llm = llm_client

    async def chat_stream(
        self,
        system_prompt: str,
        history: list[dict],
        user_message: str,
    ) -> AsyncIterator[str]:
        """流式对话，yield 文本片段。

        Args:
            system_prompt: 角色系统提示词。
            history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
            user_message: 当前用户消息。

        Yields:
            LLM 返回的文本片段。
        """
        messages = build_messages(system_prompt, history, user_message)
        async for chunk in self._llm.chat_stream(messages):
            yield chunk
