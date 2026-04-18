from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.generated import chat_service_pb2
from app.llm.client import LLMError
from app.services.chat_service import ChatServiceServicer
from app.tts.client import TTSError


def make_request(system_prompt, history, user_message):
    req = chat_service_pb2.ChatRequest()
    req.system_prompt = system_prompt
    req.user_message = user_message
    for h in history:
        msg = chat_service_pb2.Message(role=h["role"], content=h["content"])
        req.history.append(msg)
    return req


def make_request_with_voice(system_prompt, history, user_message, voice_type=""):
    req = chat_service_pb2.ChatRequest()
    req.system_prompt = system_prompt
    req.user_message = user_message
    req.voice_type = voice_type
    for h in history:
        msg = chat_service_pb2.Message(role=h["role"], content=h["content"])
        req.history.append(msg)
    return req


async def collect_responses(servicer, request, context):
    """Run ChatStream coroutine and collect all responses written via context.write()."""
    written = []
    context.write = AsyncMock(side_effect=lambda resp: written.append(resp))
    await servicer.ChatStream(request, context)
    return written


@pytest.fixture
def mock_engine():
    return MagicMock()


@pytest.fixture
def servicer(mock_engine):
    return ChatServiceServicer(mock_engine)


@pytest.mark.asyncio
async def test_chat_stream_normal(servicer, mock_engine):
    """正常流式对话：yield 多个 chunk"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        yield "你"
        yield "好"

    mock_engine.chat_stream = fake_stream
    request = make_request("你是李白", [], "你好")
    context = MagicMock()

    responses = await collect_responses(servicer, request, context)

    assert len(responses) == 2
    assert responses[0].chunk == "你"
    assert responses[1].chunk == "好"


@pytest.mark.asyncio
async def test_chat_stream_with_history(servicer, mock_engine):
    """带历史消息的对话"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        assert len(history) == 2
        assert history[0]["role"] == "user"
        yield "好的"

    mock_engine.chat_stream = fake_stream
    history = [{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好啊"}]
    request = make_request("你是李白", history, "今天天气如何？")
    context = MagicMock()

    responses = await collect_responses(servicer, request, context)

    assert len(responses) == 1
    assert responses[0].chunk == "好的"


@pytest.mark.asyncio
async def test_chat_stream_llm_error(servicer, mock_engine):
    """LLM 错误时先 yield 已有 chunk，再 yield error"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        yield "部分"
        raise LLMError("API rate limit", retryable=True)

    mock_engine.chat_stream = fake_stream
    request = make_request("system", [], "hi")
    context = MagicMock()

    responses = await collect_responses(servicer, request, context)

    assert len(responses) == 2
    assert responses[0].chunk == "部分"
    assert responses[1].error == "API rate limit"


@pytest.mark.asyncio
async def test_chat_stream_empty_response(servicer, mock_engine):
    """空历史 + 正常响应"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        assert history == []
        yield "你好"

    mock_engine.chat_stream = fake_stream
    request = make_request("system", [], "hi")
    context = MagicMock()

    responses = await collect_responses(servicer, request, context)

    assert len(responses) == 1
    assert responses[0].chunk == "你好"


# --- TTS integration tests ---

@pytest.mark.asyncio
async def test_chat_stream_with_tts(mock_engine):
    """TTS 启用时：文本 chunk + 音频 chunk 交织返回"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        yield "你好。"
        yield "我是李白。"

    mock_engine.chat_stream = fake_stream

    mock_tts = AsyncMock()
    mock_tts.synthesize = AsyncMock(side_effect=[
        b"\xff\xfb\x01",
        b"\xff\xfb\x02",
    ])

    with patch("app.services.chat_service.TTSClient", return_value=mock_tts):
        servicer = ChatServiceServicer(mock_engine)
        request = make_request_with_voice("你是李白", [], "你好", voice_type="qiniu_zh_male_test")
        context = MagicMock()

        responses = await collect_responses(servicer, request, context)

    # 2 text chunks + 2 sentence_text + 2 audio_chunk = 6
    assert len(responses) == 6
    assert responses[0].chunk == "你好。"
    assert responses[1].sentence_text == "你好。"
    assert responses[2].audio_chunk == b"\xff\xfb\x01"
    assert responses[3].chunk == "我是李白。"
    assert responses[4].sentence_text == "我是李白。"
    assert responses[5].audio_chunk == b"\xff\xfb\x02"


@pytest.mark.asyncio
async def test_chat_stream_tts_disabled(mock_engine):
    """TTS 未启用时（voice_type 为空），行为与原来一致"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        yield "你好。"

    mock_engine.chat_stream = fake_stream
    servicer = ChatServiceServicer(mock_engine)
    request = make_request_with_voice("system", [], "hi", voice_type="")
    context = MagicMock()

    responses = await collect_responses(servicer, request, context)

    assert len(responses) == 1
    assert responses[0].chunk == "你好。"


@pytest.mark.asyncio
async def test_chat_stream_tts_error_isolation(mock_engine):
    """TTS 失败不影响文本流"""

    async def fake_stream(system_prompt, history, user_message, skills=None):
        yield "你好。"
        yield "继续。"

    mock_engine.chat_stream = fake_stream

    mock_tts = AsyncMock()
    mock_tts.synthesize = AsyncMock(side_effect=[
        TTSError("TTS failed", retryable=True),
        b"\xff\xfb\x03",
    ])

    with patch("app.services.chat_service.TTSClient", return_value=mock_tts):
        servicer = ChatServiceServicer(mock_engine)
        request = make_request_with_voice("system", [], "hi", voice_type="qiniu_zh_male_test")
        context = MagicMock()

        responses = await collect_responses(servicer, request, context)

    # chunk("你好。") -> TTS fails, chunk("继续。") -> sentence_text + audio
    assert len(responses) == 4
    assert responses[0].chunk == "你好。"
    assert responses[1].chunk == "继续。"
    assert responses[2].sentence_text == "继续。"
    assert responses[3].audio_chunk == b"\xff\xfb\x03"
