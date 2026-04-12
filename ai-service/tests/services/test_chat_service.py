from unittest.mock import MagicMock

import pytest

from app.generated import chat_service_pb2
from app.llm.client import LLMError
from app.services.chat_service import ChatServiceServicer


def make_request(system_prompt, history, user_message):
    req = chat_service_pb2.ChatRequest()
    req.system_prompt = system_prompt
    req.user_message = user_message
    for h in history:
        msg = chat_service_pb2.Message(role=h["role"], content=h["content"])
        req.history.append(msg)
    return req


@pytest.fixture
def mock_engine():
    return MagicMock()


@pytest.fixture
def servicer(mock_engine):
    return ChatServiceServicer(mock_engine)


@pytest.mark.asyncio
async def test_chat_stream_normal(servicer, mock_engine):
    """正常流式对话：yield 多个 chunk"""

    async def fake_stream(system_prompt, history, user_message):
        yield "你"
        yield "好"

    mock_engine.chat_stream = fake_stream
    request = make_request("你是李白", [], "你好")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 2
    assert responses[0].chunk == "你"
    assert responses[1].chunk == "好"


@pytest.mark.asyncio
async def test_chat_stream_with_history(servicer, mock_engine):
    """带历史消息的对话"""

    async def fake_stream(system_prompt, history, user_message):
        assert len(history) == 2
        assert history[0]["role"] == "user"
        yield "好的"

    mock_engine.chat_stream = fake_stream
    history = [{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好啊"}]
    request = make_request("你是李白", history, "今天天气如何？")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 1
    assert responses[0].chunk == "好的"


@pytest.mark.asyncio
async def test_chat_stream_llm_error(servicer, mock_engine):
    """LLM 错误时先 yield 已有 chunk，再 yield error"""

    async def fake_stream(system_prompt, history, user_message):
        yield "部分"
        raise LLMError("API rate limit", retryable=True)

    mock_engine.chat_stream = fake_stream
    request = make_request("system", [], "hi")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 2
    assert responses[0].chunk == "部分"
    assert responses[1].error == "API rate limit"


@pytest.mark.asyncio
async def test_chat_stream_empty_response(servicer, mock_engine):
    """空历史 + 正常响应"""

    async def fake_stream(system_prompt, history, user_message):
        assert history == []
        yield "你好"

    mock_engine.chat_stream = fake_stream
    request = make_request("system", [], "hi")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 1
    assert responses[0].chunk == "你好"
