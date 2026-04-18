"""对话编排引擎：拼装消息 + 调用 LLM 流式输出 + 工具调用循环。"""

import json
import logging
from collections.abc import AsyncIterator

from app.core.prompt_builder import build_messages
from app.llm.client import LLMClient, TextChunk, ToolCallInfo
from app.tools.registry import execute_tool, get_tools_definitions

logger = logging.getLogger(__name__)


class DialogueEngine:
    """对话编排引擎：拼装消息 + 调用 LLM 流式输出。"""

    def __init__(self, llm_client: LLMClient):
        self._llm = llm_client

    async def chat_stream(
        self,
        system_prompt: str,
        history: list[dict],
        user_message: str,
        skills: list[dict] | None = None,
    ) -> AsyncIterator[str]:
        """流式对话，yield 文本片段。

        Args:
            system_prompt: 角色系统提示词。
            history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
            user_message: 当前用户消息。
            skills: 角色技能列表 [{"name": "观星", "id": "weather", "desc": "预测天气"}]。

        Yields:
            LLM 返回的文本片段。
        """
        skill_ids = [s["id"] for s in skills] if skills else []
        tools = get_tools_definitions(skill_ids) if skill_ids else None
        messages = build_messages(system_prompt, history, user_message, skills=skill_ids)

        tool_calls: list[ToolCallInfo] = []

        async for event in self._llm.chat_stream(messages, tools=tools):
            if isinstance(event, TextChunk):
                yield event.content
            elif isinstance(event, ToolCallInfo):
                tool_calls.append(event)

        # 如果有工具调用，执行并再次请求 LLM
        if tool_calls:
            async for chunk in self._handle_tool_calls(messages, tool_calls):
                yield chunk

    async def _handle_tool_calls(
        self,
        messages: list[dict],
        tool_calls: list[ToolCallInfo],
    ) -> AsyncIterator[str]:
        """执行工具调用并将结果回传 LLM。"""
        # 追加 assistant 的 tool_calls 消息
        assistant_msg = {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": tc.arguments,
                    },
                }
                for tc in tool_calls
            ],
        }
        messages.append(assistant_msg)

        # 逐个执行工具并追加结果
        for tc in tool_calls:
            try:
                args = json.loads(tc.arguments) if tc.arguments else {}
                result = await execute_tool(tc.name, args)
            except Exception as e:
                logger.warning("Tool execution failed for %s: %s", tc.name, e)
                result = f"工具调用失败：{e}"

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result,
            })

        # 再次请求 LLM（不带 tools，确保直接生成文本）
        async for event in self._llm.chat_stream(messages, tools=None):
            if isinstance(event, TextChunk):
                yield event.content
