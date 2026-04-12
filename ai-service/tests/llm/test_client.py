from unittest.mock import AsyncMock, patch

import pytest
from openai import APITimeoutError, AuthenticationError, RateLimitError

from app.llm.client import LLMClient, LLMError
from app.llm.config import LLMConfig


@pytest.fixture
def config(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    return LLMConfig()


@pytest.fixture
def client(config):
    return LLMClient(config)


# --- chat() tests ---


@pytest.mark.asyncio
async def test_chat_returns_content(client):
    """chat() 返回完整回复文本"""
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "我是李白，诗仙在此！"

    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock, return_value=mock_response):
        messages = [
            {"role": "system", "content": "你是李白"},
            {"role": "user", "content": "你好"},
        ]
        result = await client.chat(messages)
    assert result == "我是李白，诗仙在此！"


@pytest.mark.asyncio
async def test_chat_passes_correct_params(client):
    """chat() 传递正确参数给 OpenAI SDK"""
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "ok"

    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock, return_value=mock_response) as mock_create:
        messages = [
            {"role": "system", "content": "system prompt"},
            {"role": "user", "content": "hi"},
        ]
        await client.chat(messages)
        mock_create.assert_called_once()
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["model"] == "doubao-seed-2.0-pro"
        assert call_kwargs["stream"] is False
        assert call_kwargs["max_tokens"] == 2048
        assert call_kwargs["temperature"] == 0.7
        assert call_kwargs["messages"] == messages


# --- chat_stream() tests ---


def _make_chunk(content: str | None) -> AsyncMock:
    """构造模拟的 stream chunk"""
    chunk = AsyncMock()
    chunk.choices = [AsyncMock()]
    chunk.choices[0].delta = AsyncMock()
    chunk.choices[0].delta.content = content
    return chunk


@pytest.mark.asyncio
async def test_chat_stream_yields_chunks(client):
    """chat_stream() 逐 chunk 输出"""
    chunks = [_make_chunk("你"), _make_chunk("好"), _make_chunk("！"), _make_chunk(None)]

    async def mock_stream(**kwargs):
        for chunk in chunks:
            yield chunk

    async def mock_create_fn(**kwargs):
        return mock_stream(**kwargs)

    with patch.object(client._client.chat.completions, "create", side_effect=mock_create_fn):
        messages = [{"role": "system", "content": "system"}, {"role": "user", "content": "你好"}]
        result = []
        async for text in client.chat_stream(messages):
            result.append(text)
    assert result == ["你", "好", "！"]


@pytest.mark.asyncio
async def test_chat_stream_passes_correct_params(client):
    """chat_stream() 传递 stream=True"""
    async def mock_stream(**kwargs):
        yield _make_chunk("ok")

    async def mock_create_fn(**kwargs):
        return mock_stream(**kwargs)

    with patch.object(client._client.chat.completions, "create", side_effect=mock_create_fn) as mock_create:
        messages = [{"role": "system", "content": "system"}, {"role": "user", "content": "hi"}]
        async for _ in client.chat_stream(messages):
            break
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["stream"] is True
        assert call_kwargs["model"] == "doubao-seed-2.0-pro"


# --- error handling tests ---


def _make_response(status_code: int, message: str) -> AsyncMock:
    resp = AsyncMock()
    resp.status_code = status_code
    resp.text = message
    return resp


@pytest.mark.asyncio
async def test_chat_authentication_error(client):
    """AuthenticationError → LLMError(retryable=False)"""
    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock,
                      side_effect=AuthenticationError(
                          message="Invalid API key",
                          response=_make_response(401, "Unauthorized"),
                          body=None,
                      )):
        with pytest.raises(LLMError) as exc_info:
            await client.chat([{"role": "user", "content": "hi"}])
        assert exc_info.value.retryable is False


@pytest.mark.asyncio
async def test_chat_rate_limit_error(client):
    """RateLimitError → LLMError(retryable=True)"""
    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock,
                      side_effect=RateLimitError(
                          message="Rate limit exceeded",
                          response=_make_response(429, "Too Many Requests"),
                          body=None,
                      )):
        with pytest.raises(LLMError) as exc_info:
            await client.chat([{"role": "user", "content": "hi"}])
        assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_chat_timeout_error(client):
    """APITimeoutError → LLMError(retryable=True)"""
    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock,
                      side_effect=APITimeoutError(request=AsyncMock())):
        with pytest.raises(LLMError) as exc_info:
            await client.chat([{"role": "user", "content": "hi"}])
        assert exc_info.value.retryable is True
