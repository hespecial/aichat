from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMClient, LLMError, TextChunk, ToolCallInfo


@pytest.fixture
def mock_client():
    client = MagicMock(spec=LLMClient)
    return client


@pytest.fixture
def engine(mock_client):
    return DialogueEngine(mock_client)


@pytest.mark.asyncio
async def test_chat_stream_calls_build_messages_then_llm(engine, mock_client):
    """chat_stream 先拼装消息，再传给 LLMClient"""

    async def fake_stream(*args, **kwargs):
        yield TextChunk(content="你")
        yield TextChunk(content="好")

    mock_client.chat_stream = MagicMock(return_value=fake_stream())

    system_prompt = "你是李白"
    history = [{"role": "user", "content": "早上好"}]
    user_message = "今天天气如何？"

    result = []
    async for chunk in engine.chat_stream(system_prompt, history, user_message):
        result.append(chunk)

    assert result == ["你", "好"]
    mock_client.chat_stream.assert_called_once()
    called_messages = mock_client.chat_stream.call_args.args[0]
    assert called_messages[0] == {"role": "system", "content": "你是李白"}
    assert called_messages[-1] == {"role": "user", "content": "今天天气如何？"}


@pytest.mark.asyncio
async def test_chat_stream_with_empty_history(engine, mock_client):
    """空历史时消息列表只有 system + user"""

    async def fake_stream(*args, **kwargs):
        yield TextChunk(content="hello")

    mock_client.chat_stream = MagicMock(return_value=fake_stream())

    result = []
    async for chunk in engine.chat_stream("system", [], "hi"):
        result.append(chunk)

    called_messages = mock_client.chat_stream.call_args.args[0]
    assert len(called_messages) == 2
    assert called_messages[0] == {"role": "system", "content": "system"}
    assert called_messages[1] == {"role": "user", "content": "hi"}


@pytest.mark.asyncio
async def test_chat_stream_propagates_llm_error(engine, mock_client):
    """LLMError 透传，不额外包装"""

    async def fake_stream(*args, **kwargs):
        raise LLMError("API error", retryable=True)
        yield  # make this an async generator

    mock_client.chat_stream = MagicMock(return_value=fake_stream())

    with pytest.raises(LLMError) as exc_info:
        async for _ in engine.chat_stream("system", [], "hi"):
            pass
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_chat_stream_respects_max_history(engine, mock_client):
    """超过默认 max_history 时截断"""

    async def fake_stream(*args, **kwargs):
        yield TextChunk(content="ok")

    mock_client.chat_stream = MagicMock(return_value=fake_stream())

    history = [{"role": "user", "content": f"msg{i}"} for i in range(25)]
    result = []
    async for chunk in engine.chat_stream("system", history, "new"):
        result.append(chunk)

    called_messages = mock_client.chat_stream.call_args.args[0]
    # system + 20 (default max_history) + user = 22
    assert len(called_messages) == 22


@pytest.mark.asyncio
async def test_chat_stream_with_tool_call(mock_client):
    """技能场景：LLM 返回 tool_call → 执行工具 → 二次请求 → yield 文本"""
    from unittest.mock import patch

    tc = ToolCallInfo(id="call_1", name="weather", arguments='{"city": "北京"}')

    # 第一次流：yield ToolCallInfo
    async def first_stream(*args, **kwargs):
        yield tc

    # 第二次流：yield 文本
    async def second_stream(*args, **kwargs):
        yield TextChunk(content="北京今天")
        yield TextChunk(content="晴天")

    mock_client.chat_stream = MagicMock(side_effect=[first_stream(), second_stream()])

    with patch("app.core.dialogue_engine.execute_tool", new_callable=AsyncMock, return_value="北京市，晴，25°C"):
        engine = DialogueEngine(mock_client)
        result = []
        async for chunk in engine.chat_stream(
            "你是诸葛亮", [], "今天北京天气如何",
            skills=[{"name": "观星", "id": "weather", "desc": "预测天气"}],
        ):
            result.append(chunk)

    assert result == ["北京今天", "晴天"]
    assert mock_client.chat_stream.call_count == 2


@pytest.mark.asyncio
async def test_chat_stream_tool_failure_graceful(mock_client):
    """工具执行失败时，错误信息回传 LLM 生成回复"""
    from unittest.mock import patch

    tc = ToolCallInfo(id="call_1", name="weather", arguments='{"city": "火星"}')

    async def first_stream(*args, **kwargs):
        yield tc

    async def second_stream(*args, **kwargs):
        yield TextChunk(content="抱歉，查不到")

    mock_client.chat_stream = MagicMock(side_effect=[first_stream(), second_stream()])

    with patch("app.core.dialogue_engine.execute_tool", new_callable=AsyncMock, return_value="未找到城市「火星」"):
        engine = DialogueEngine(mock_client)
        result = []
        async for chunk in engine.chat_stream(
            "你是诸葛亮", [], "火星天气",
            skills=[{"name": "观星", "id": "weather", "desc": "预测天气"}],
        ):
            result.append(chunk)

    assert result == ["抱歉，查不到"]
