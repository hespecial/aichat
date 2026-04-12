from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMClient, LLMError
from app.llm.config import LLMConfig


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

    async def fake_stream(messages):
        yield "你"
        yield "好"

    mock_client.chat_stream = MagicMock(return_value=fake_stream([]))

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

    async def fake_stream(messages):
        yield "hello"

    mock_client.chat_stream = MagicMock(return_value=fake_stream([]))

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

    async def fake_stream(messages):
        raise LLMError("API error", retryable=True)
        yield  # make this an async generator

    mock_client.chat_stream = MagicMock(return_value=fake_stream([]))

    with pytest.raises(LLMError) as exc_info:
        async for _ in engine.chat_stream("system", [], "hi"):
            pass
    assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_chat_stream_respects_max_history(engine, mock_client):
    """超过默认 max_history 时截断"""

    async def fake_stream(messages):
        yield "ok"

    mock_client.chat_stream = MagicMock(return_value=fake_stream([]))

    history = [{"role": "user", "content": f"msg{i}"} for i in range(25)]
    result = []
    async for chunk in engine.chat_stream("system", history, "new"):
        result.append(chunk)

    called_messages = mock_client.chat_stream.call_args.args[0]
    # system + 20 (default max_history) + user = 22
    assert len(called_messages) == 22
