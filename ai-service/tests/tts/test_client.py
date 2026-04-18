import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.tts.client import TTSError, TTSClient
from app.tts.config import TTSConfig


class _FakeAsyncIterator:
    """Helper: wraps a sync iterable so `async for` works in tests."""

    def __init__(self, items):
        self._items = iter(items)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self._items)
        except StopIteration:
            raise StopAsyncIteration

from app.tts.client import TTSError, TTSClient
from app.tts.config import TTSConfig


@pytest.fixture
def config():
    return TTSConfig(api_key="test-key", base_url="example.com")


@pytest.fixture
def client(config):
    return TTSClient(config)


def test_tts_error_retryable():
    """TTSError retryable 标记"""
    err = TTSError("timeout", retryable=True)
    assert err.retryable is True
    assert str(err) == "timeout"


def test_tts_error_not_retryable():
    """TTSError 非 retryable"""
    err = TTSError("invalid voice", retryable=False)
    assert err.retryable is False


@pytest.mark.asyncio
async def test_synthesize_success(client):
    """正常合成：返回完整 MP3 bytes"""
    import base64

    fake_audio = b"\xff\xfb\x90\x00"

    responses = [
        {"reqid": "1", "sequence": 1, "data": base64.b64encode(fake_audio[:2]).decode()},
        {"reqid": "1", "sequence": 2, "data": base64.b64encode(fake_audio[2:]).decode()},
        {"reqid": "1", "sequence": -1, "data": ""},
    ]

    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.close = AsyncMock()
    mock_ws.__aenter__ = AsyncMock(return_value=mock_ws)
    mock_ws.__aexit__ = AsyncMock(return_value=False)
    # Support `async for raw in ws`
    mock_ws.__aiter__ = MagicMock(return_value=_FakeAsyncIterator([json.dumps(r) for r in responses]))

    with patch("websockets.connect", return_value=mock_ws):
        result = await client.synthesize("你好。", "qiniu_zh_male_test")

    assert result == fake_audio


@pytest.mark.asyncio
async def test_synthesize_connection_error(client):
    """WSS 连接失败 → retryable TTSError"""
    with patch("websockets.connect", side_effect=OSError("connection refused")):
        with pytest.raises(TTSError) as exc_info:
            await client.synthesize("你好。", "qiniu_zh_male_test")
        assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_synthesize_empty_text(client):
    """空文本直接返回空 bytes"""
    result = await client.synthesize("", "qiniu_zh_male_test")
    assert result == b""
