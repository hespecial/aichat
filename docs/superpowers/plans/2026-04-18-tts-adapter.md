# Phase 4.1 — TTS 适配层实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 ai-service 内实现句级流式 TTS 模块，复用 ChatStream gRPC 流返回音频。

**Architecture:** 新建 `app/tts/` 模块（SentenceSplitter + TTSClient + TTSConfig），在 ChatServiceServicer 层叠加 TTS 能力。扩展 proto 新增 voice_type 请求字段和 audio_chunk/sentence_text 响应字段。

**Tech Stack:** Python 3.11+, websockets (异步 WSS 客户端), pydantic-settings, gRPC, pytest + pytest-asyncio

**Spec:** `docs/superpowers/specs/2026-04-18-tts-adapter-design.md`

---

## File Structure

| Action | File | Responsibility |
|--------|------|----------------|
| Create | `ai-service/app/tts/__init__.py` | 导出 TTSClient, TTSConfig, TTSError, SentenceSplitter |
| Create | `ai-service/app/tts/config.py` | TTSConfig: pydantic-settings, env_prefix="TTS_" |
| Create | `ai-service/app/tts/splitter.py` | SentenceSplitter: 句级切分纯函数 |
| Create | `ai-service/app/tts/client.py` | TTSClient + TTSError: 七牛 WSS TTS 封装 |
| Modify | `ai-service/proto/chat_service.proto` | 新增 voice_type, audio_chunk, sentence_text 字段 |
| Modify | `ai-service/app/generated/chat_service_pb2.py` | protoc 重新生成 |
| Modify | `ai-service/app/generated/chat_service_pb2_grpc.py` | protoc 重新生成 |
| Modify | `ai-service/app/services/chat_service.py` | Servicer 叠加 TTS 层 |
| Modify | `ai-service/pyproject.toml` | 新增 websockets 依赖 |
| Modify | `ai-service/.env` | 新增 TTS_ 环境变量 |
| Create | `ai-service/tests/tts/__init__.py` | 测试包 |
| Create | `ai-service/tests/tts/test_splitter.py` | SentenceSplitter 单元测试 |
| Create | `ai-service/tests/tts/test_client.py` | TTSClient 单元测试 |
| Create | `ai-service/tests/tts/test_config.py` | TTSConfig 单元测试 |
| Modify | `ai-service/tests/services/test_chat_service.py` | 新增 TTS 集成测试 |

---

### Task 1: Add websockets dependency

**Files:**
- Modify: `ai-service/pyproject.toml`

- [ ] **Step 1: Add websockets to dependencies**

In `ai-service/pyproject.toml`, add `websockets` to the `dependencies` list:

```toml
dependencies = [
    "grpcio>=1.60.0",
    "grpcio-tools>=1.60.0",
    "protobuf>=4.25.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "openai>=1.10.0",
    "mcp>=0.9.0",
    "httpx>=0.26.0",
    "websockets>=12.0",
]
```

- [ ] **Step 2: Sync dependencies**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv sync`
Expected: `Resolved X packages, installed X packages` with websockets included.

- [ ] **Step 3: Verify websockets is importable**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "import websockets; print(websockets.__version__)"`
Expected: prints version number (e.g. `14.1` or higher).

- [ ] **Step 4: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/pyproject.toml ai-service/uv.lock
git commit -m "chore(ai-service): add websockets dependency for TTS"
```

---

### Task 2: Create TTSConfig

**Files:**
- Create: `ai-service/app/tts/__init__.py`
- Create: `ai-service/app/tts/config.py`
- Create: `ai-service/tests/tts/__init__.py`
- Create: `ai-service/tests/tts/test_config.py`
- Modify: `ai-service/.env`

- [ ] **Step 1: Write the failing test for TTSConfig**

Create `ai-service/tests/tts/__init__.py` (empty file).

Create `ai-service/tests/tts/test_config.py`:

```python
import os

from app.tts.config import TTSConfig


def test_default_values():
    """TTSConfig 默认值"""
    config = TTSConfig(api_key="test-key")
    assert config.base_url == "qnaigc.com"
    assert config.api_key == "test-key"
    assert config.encoding == "mp3"
    assert config.speed_ratio == 1.0


def test_env_override():
    """环境变量覆盖默认值"""
    os.environ["TTS_BASE_URL"] = "custom.host.com"
    os.environ["TTS_API_KEY"] = "env-key"
    os.environ["TTS_ENCODING"] = "ogg"
    os.environ["TTS_SPEED_RATIO"] = "1.5"
    try:
        config = TTSConfig()
        assert config.base_url == "custom.host.com"
        assert config.api_key == "env-key"
        assert config.encoding == "ogg"
        assert config.speed_ratio == 1.5
    finally:
        del os.environ["TTS_BASE_URL"]
        del os.environ["TTS_API_KEY"]
        del os.environ["TTS_ENCODING"]
        del os.environ["TTS_SPEED_RATIO"]


def test_env_prefix():
    """env_prefix 为 TTS_"""
    assert TTSConfig.model_config["env_prefix"] == "TTS_"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.tts'`

- [ ] **Step 3: Create tts package and TTSConfig**

Create `ai-service/app/tts/__init__.py`:

```python
```

(empty file — will populate exports after all modules are created)

Create `ai-service/app/tts/config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class TTSConfig(BaseSettings):
    base_url: str = "qnaigc.com"
    api_key: str
    encoding: str = "mp3"
    speed_ratio: float = 1.0

    model_config = SettingsConfigDict(env_prefix="TTS_", env_file=".env")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/test_config.py -v`
Expected: 3 passed.

- [ ] **Step 5: Add TTS env vars to .env**

Append to `ai-service/.env`:

```
TTS_API_KEY=sk-d24ba13e6bdad5178b3693b66ab0c22e5a88abe41aa74a3e497268c61ae98908
```

Note: TTS uses the same API key as LLM (same qnaigc.com platform). `TTS_BASE_URL` uses the default value `qnaigc.com`.

- [ ] **Step 6: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/app/tts/__init__.py ai-service/app/tts/config.py ai-service/tests/tts/__init__.py ai-service/tests/tts/test_config.py ai-service/.env
git commit -m "feat(ai-service): add TTSConfig with pydantic-settings"
```

---

### Task 3: Create SentenceSplitter

**Files:**
- Create: `ai-service/app/tts/splitter.py`
- Create: `ai-service/tests/tts/test_splitter.py`

- [ ] **Step 1: Write the failing tests for SentenceSplitter**

Create `ai-service/tests/tts/test_splitter.py`:

```python
from app.tts.splitter import SentenceSplitter


def test_single_sentence_ending():
    """单个句号结尾的句子"""
    s = SentenceSplitter()
    result = s.add("你好。")
    assert result == ["你好。"]
    assert s.flush() is None


def test_no_ending():
    """没有句末标点，累积在 buffer 中"""
    s = SentenceSplitter()
    result = s.add("你好")
    assert result == []
    result = s.add("世界")
    assert result == []
    assert s.flush() == "你好世界"


def test_multiple_chunks_one_sentence():
    """多个 chunk 组成一个句子"""
    s = SentenceSplitter()
    assert s.add("你") == []
    assert s.add("好") == []
    assert s.add("，") == []
    assert s.add("我") == []
    assert s.add("是") == []
    assert s.add("李") == []
    assert s.add("白") == []
    result = s.add("。")
    assert result == ["你好，我是李白。"]
    assert s.flush() is None


def test_multiple_sentences_in_one_chunk():
    """一个 chunk 包含多个句子"""
    s = SentenceSplitter()
    result = s.add("你好。我是李白。")
    assert result == ["你好。", "我是李白。"]
    assert s.flush() is None


def test_mixed_chunks_and_sentences():
    """混合场景：多个 chunk 后出现多句"""
    s = SentenceSplitter()
    assert s.add("第一句") == []
    result = s.add("完成。第二句也完成！")
    assert result == ["第一句完成。", "第二句也完成！"]
    assert s.flush() is None


def test_all_endings():
    """所有句末标点都能触发切分"""
    for ending in "。！？…；":
        s = SentenceSplitter()
        result = s.add(f"内容{ending}")
        assert result == [f"内容{ending}"], f"Failed for ending: {ending}"


def test_newline_as_ending():
    """换行符也触发切分"""
    s = SentenceSplitter()
    result = s.add("第一行\n第二行\n")
    assert result == ["第一行\n", "第二行\n"]


def test_flush_remaining():
    """flush 返回 buffer 中剩余文本"""
    s = SentenceSplitter()
    s.add("你好。剩余部分")
    assert s.flush() == "剩余部分"
    assert s.flush() is None  # 第二次 flush 返回 None


def test_flush_empty():
    """buffer 为空时 flush 返回 None"""
    s = SentenceSplitter()
    assert s.flush() is None


def test_empty_chunk():
    """空 chunk 不影响 buffer"""
    s = SentenceSplitter()
    assert s.add("") == []
    assert s.flush() is None


def test_strip_sentences():
    """切分结果 strip 后为空则不返回"""
    s = SentenceSplitter()
    result = s.add("。")
    # "。" strip 后为 "。" (非空)，所以会返回
    assert result == ["。"]


def test_reuse_after_flush():
    """flush 后可以继续使用"""
    s = SentenceSplitter()
    s.add("第一句。")
    s.flush()
    assert s.add("第二句。") == ["第二句。"]
    assert s.flush() is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/test_splitter.py -v`
Expected: FAIL — `ImportError: cannot import name 'SentenceSplitter'`

- [ ] **Step 3: Implement SentenceSplitter**

Create `ai-service/app/tts/splitter.py`:

```python
from __future__ import annotations


class SentenceSplitter:
    """累积 LLM 文本流，按句子边界切分。"""

    SENTENCE_ENDINGS = set("。！？…；\n")

    def __init__(self) -> None:
        self._buffer = ""

    def add(self, chunk: str) -> list[str]:
        """追加一个文本 chunk，返回所有检测到的完整句子。"""
        self._buffer += chunk
        return self._split_buffer()

    def flush(self) -> str | None:
        """返回 buffer 中剩余的未完成文本（LLM 流结束时调用）。"""
        if not self._buffer:
            return None
        remaining = self._buffer
        self._buffer = ""
        return remaining

    def _split_buffer(self) -> list[str]:
        """扫描 buffer，按句末标点拆分为完整句子。"""
        sentences: list[str] = []
        while True:
            # 找到最前面的句末标点位置
            idx = -1
            for i, ch in enumerate(self._buffer):
                if ch in self.SENTENCE_ENDINGS:
                    idx = i
                    break
            if idx == -1:
                break
            # 截取到句末标点位置（含标点）
            sentence = self._buffer[: idx + 1]
            self._buffer = self._buffer[idx + 1 :]
            if sentence.strip():
                sentences.append(sentence)
        return sentences
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/test_splitter.py -v`
Expected: all 12 tests passed.

- [ ] **Step 5: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/app/tts/splitter.py ai-service/tests/tts/test_splitter.py
git commit -m "feat(ai-service): add SentenceSplitter with unit tests"
```

---

### Task 4: Create TTSClient + TTSError

**Files:**
- Create: `ai-service/app/tts/client.py`
- Create: `ai-service/tests/tts/test_client.py`

- [ ] **Step 1: Write the failing tests for TTSClient**

Create `ai-service/tests/tts/test_client.py`:

```python
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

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

    fake_audio = b"\xff\xfb\x90\x00"  # MP3 header bytes

    # 模拟两个分片 + 结束标记
    responses = [
        {"reqid": "1", "sequence": 1, "data": base64.b64encode(fake_audio[:2]).decode()},
        {"reqid": "1", "sequence": 2, "data": base64.b64encode(fake_audio[2:]).decode()},
        {"reqid": "1", "sequence": -1, "data": ""},
    ]

    mock_ws = AsyncMock()
    # recv 返回 JSON 字符串
    mock_ws.recv = AsyncMock(side_effect=[json.dumps(r) for r in responses])
    mock_ws.send = AsyncMock()
    mock_ws.close = AsyncMock()

    with patch("app.tts.client.websockets.connect", return_value=mock_ws):
        # websockets.connect 需要是 async context manager
        mock_ws.__aenter__ = AsyncMock(return_value=mock_ws)
        mock_ws.__aexit__ = AsyncMock(return_value=False)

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/test_client.py -v`
Expected: FAIL — `ImportError: cannot import name 'TTSClient'`

- [ ] **Step 3: Implement TTSClient + TTSError**

Create `ai-service/app/tts/client.py`:

```python
from __future__ import annotations

import base64
import json
import logging

import websockets

from app.tts.config import TTSConfig

logger = logging.getLogger(__name__)


class TTSError(Exception):
    """TTS 合成异常。"""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class TTSClient:
    """七牛云 WSS TTS 客户端。"""

    def __init__(self, config: TTSConfig) -> None:
        self._config = config

    async def synthesize(self, text: str, voice_type: str) -> bytes:
        """将文本合成为 MP3 音频。

        Args:
            text: 完整句子文本。
            voice_type: 音色标识（如 "qiniu_zh_male_gzjjxb"）。

        Returns:
            MP3 二进制数据。

        Raises:
            TTSError: 合成失败。
        """
        if not text:
            return b""

        url = f"wss://{self._config.base_url}/v1/voice/tts"
        payload = json.dumps({
            "audio": {
                "voice_type": voice_type,
                "encoding": self._config.encoding,
                "speed_ratio": self._config.speed_ratio,
            },
            "request": {
                "text": text,
            },
        })
        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
        }

        try:
            async with websockets.connect(url, additional_headers=headers) as ws:
                await ws.send(payload)
                audio = b""
                async for raw in ws:
                    resp = json.loads(raw)
                    data = resp.get("data", "")
                    if data:
                        audio += base64.b64decode(data)
                    if resp.get("sequence", 0) < 0:
                        break
                return audio
        except (OSError, websockets.exceptions.WebSocketException) as e:
            raise TTSError(f"TTS connection failed: {e}", retryable=True) from e
        except Exception as e:
            raise TTSError(f"TTS error: {e}", retryable=False) from e
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/test_client.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/app/tts/client.py ai-service/tests/tts/test_client.py
git commit -m "feat(ai-service): add TTSClient with WSS protocol and unit tests"
```

---

### Task 5: Populate tts __init__.py exports

**Files:**
- Modify: `ai-service/app/tts/__init__.py`

- [ ] **Step 1: Update __init__.py with exports**

Overwrite `ai-service/app/tts/__init__.py`:

```python
from app.tts.client import TTSError, TTSClient
from app.tts.config import TTSConfig
from app.tts.splitter import SentenceSplitter

__all__ = ["TTSClient", "TTSConfig", "TTSError", "SentenceSplitter"]
```

- [ ] **Step 2: Verify all tests still pass**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/tts/ -v`
Expected: all tests passed (config 3 + splitter 12 + client 4 = 19).

- [ ] **Step 3: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/app/tts/__init__.py
git commit -m "feat(ai-service): add tts package exports"
```

---

### Task 6: Extend gRPC Proto

**Files:**
- Modify: `ai-service/proto/chat_service.proto`
- Regenerate: `ai-service/app/generated/chat_service_pb2.py`
- Regenerate: `ai-service/app/generated/chat_service_pb2_grpc.py`

- [ ] **Step 1: Update proto file**

Overwrite `ai-service/proto/chat_service.proto`:

```protobuf
syntax = "proto3";
package aiservice;

option go_package = "ai-chat/rpc";

service ChatService {
  rpc ChatStream(ChatRequest) returns (stream ChatResponse);
}

message ChatRequest {
  string system_prompt = 1;
  repeated Message history = 2;
  string user_message = 3;
  string voice_type = 4;      // 音色标识，空则不生成音频
}

message Message {
  string role = 1;
  string content = 2;
}

message ChatResponse {
  oneof payload {
    string chunk = 1;           // LLM 文本 chunk
    string error = 2;
    bytes audio_chunk = 3;      // 完整句子的 MP3 音频
    string sentence_text = 4;   // 对应的句子原文
  }
}
```

- [ ] **Step 2: Regenerate proto files**

Run: `cd /Users/luxiao/project/ai-chat && make proto`
Expected: `Proto files generated successfully!`

- [ ] **Step 3: Verify new fields exist in generated code**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "from app.generated import chat_service_pb2; req = chat_service_pb2.ChatRequest(); req.voice_type = 'test'; resp = chat_service_pb2.ChatResponse(audio_chunk=b'\\x00'); resp2 = chat_service_pb2.ChatResponse(sentence_text='hi'); print('OK')"`
Expected: `OK`

- [ ] **Step 4: Verify existing tests still pass**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/ -v`
Expected: all existing tests passed (proto changes are additive, backward compatible).

- [ ] **Step 5: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/proto/chat_service.proto ai-service/app/generated/
git commit -m "feat(proto): extend ChatRequest/ChatResponse with TTS fields"
```

---

### Task 7: Update ChatServiceServicer with TTS layer

**Files:**
- Modify: `ai-service/app/services/chat_service.py`
- Modify: `ai-service/tests/services/test_chat_service.py`

- [ ] **Step 1: Write the failing tests for TTS integration**

Append to `ai-service/tests/services/test_chat_service.py`:

```python
from unittest.mock import AsyncMock, patch

from app.tts.client import TTSError


def make_request_with_voice(system_prompt, history, user_message, voice_type=""):
    req = chat_service_pb2.ChatRequest()
    req.system_prompt = system_prompt
    req.user_message = user_message
    req.voice_type = voice_type
    for h in history:
        msg = chat_service_pb2.Message(role=h["role"], content=h["content"])
        req.history.append(msg)
    return req


@pytest.mark.asyncio
async def test_chat_stream_with_tts(mock_engine):
    """TTS 启用时：文本 chunk + 音频 chunk 交织返回"""

    async def fake_stream(system_prompt, history, user_message):
        yield "你好。"
        yield "我是李白。"

    mock_engine.chat_stream = fake_stream

    mock_tts = AsyncMock()
    mock_tts.synthesize = AsyncMock(side_effect=[
        b"\xff\xfb\x01",  # fake mp3 for "你好。"
        b"\xff\xfb\x02",  # fake mp3 for "我是李白。"
    ])

    with patch("app.services.chat_service.TTSClient", return_value=mock_tts):
        from app.services.chat_service import ChatServiceServicer

        servicer = ChatServiceServicer(mock_engine)
        request = make_request_with_voice("你是李白", [], "你好", voice_type="qiniu_zh_male_test")
        context = MagicMock()

        responses = []
        async for resp in servicer.ChatStream(request, context):
            responses.append(resp)

    # 2 text chunks + 2 audio chunks = 4
    assert len(responses) == 4
    assert responses[0].chunk == "你好。"
    assert responses[1].audio_chunk == b"\xff\xfb\x01"
    assert responses[1].sentence_text == "你好。"
    assert responses[2].chunk == "我是李白。"
    assert responses[3].audio_chunk == b"\xff\xfb\x02"
    assert responses[3].sentence_text == "我是李白。"


@pytest.mark.asyncio
async def test_chat_stream_tts_disabled(mock_engine):
    """TTS 未启用时（voice_type 为空），行为与原来一致"""

    async def fake_stream(system_prompt, history, user_message):
        yield "你好。"

    mock_engine.chat_stream = fake_stream
    servicer = ChatServiceServicer(mock_engine)
    request = make_request_with_voice("system", [], "hi", voice_type="")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 1
    assert responses[0].chunk == "你好。"


@pytest.mark.asyncio
async def test_chat_stream_tts_error_isolation(mock_engine):
    """TTS 失败不影响文本流"""

    async def fake_stream(system_prompt, history, user_message):
        yield "你好。"
        yield "继续。"

    mock_engine.chat_stream = fake_stream

    # 第一个句子 TTS 失败，第二个成功
    mock_tts = AsyncMock()
    mock_tts.synthesize = AsyncMock(side_effect=[
        TTSError("TTS failed", retryable=True),
        b"\xff\xfb\x03",
    ])

    with patch("app.services.chat_service.TTSClient", return_value=mock_tts):
        from app.services.chat_service import ChatServiceServicer

        servicer = ChatServiceServicer(mock_engine)
        request = make_request_with_voice("system", [], "hi", voice_type="qiniu_zh_male_test")
        context = MagicMock()

        responses = []
        async for resp in servicer.ChatStream(request, context):
            responses.append(resp)

    # 2 text chunks + 1 audio chunk (first TTS failed, second succeeded)
    assert len(responses) == 3
    assert responses[0].chunk == "你好。"
    assert responses[1].chunk == "继续。"
    assert responses[2].audio_chunk == b"\xff\xfb\x03"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/services/test_chat_service.py::test_chat_stream_with_tts -v`
Expected: FAIL — TTSClient not imported or servicer doesn't use TTS yet.

- [ ] **Step 3: Implement TTS layer in ChatServiceServicer**

Overwrite `ai-service/app/services/chat_service.py`:

```python
import logging

from app.generated import chat_service_pb2, chat_service_pb2_grpc
from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMError
from app.tts.client import TTSError, TTSClient
from app.tts.config import TTSConfig
from app.tts.splitter import SentenceSplitter

logger = logging.getLogger(__name__)


class ChatServiceServicer(chat_service_pb2_grpc.ChatServiceServicer):
    """gRPC 服务：包装 DialogueEngine，暴露流式 ChatStream RPC。"""

    def __init__(self, dialogue_engine: DialogueEngine):
        self._engine = dialogue_engine

    async def ChatStream(self, request, context):
        history = [{"role": msg.role, "content": msg.content} for msg in request.history]
        tts_enabled = bool(request.voice_type)

        if tts_enabled:
            tts_client = TTSClient(TTSConfig())
            splitter = SentenceSplitter()

        try:
            async for chunk in self._engine.chat_stream(
                system_prompt=request.system_prompt,
                history=history,
                user_message=request.user_message,
            ):
                await context.write(
                    chat_service_pb2.ChatResponse(chunk=chunk)
                )

                if tts_enabled:
                    sentences = splitter.add(chunk)
                    for sentence in sentences:
                        try:
                            audio = await tts_client.synthesize(sentence, request.voice_type)
                            await context.write(
                                chat_service_pb2.ChatResponse(
                                    audio_chunk=audio,
                                    sentence_text=sentence,
                                )
                            )
                        except TTSError as e:
                            logger.warning("TTS failed for sentence '%s': %s", sentence, e)

            # Flush remaining text in buffer
            if tts_enabled:
                remaining = splitter.flush()
                if remaining:
                    try:
                        audio = await tts_client.synthesize(remaining, request.voice_type)
                        await context.write(
                            chat_service_pb2.ChatResponse(
                                audio_chunk=audio,
                                sentence_text=remaining,
                            )
                        )
                    except TTSError as e:
                        logger.warning("TTS failed for remaining text '%s': %s", remaining, e)

        except LLMError as e:
            logger.warning("LLM error in ChatStream: %s", e)
            await context.write(
                chat_service_pb2.ChatResponse(error=str(e))
            )
        except Exception as e:
            logger.exception("Unexpected error in ChatStream")
            await context.write(
                chat_service_pb2.ChatResponse(error=f"内部错误: {e}")
            )
```

- [ ] **Step 4: Run all tests to verify everything passes**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/ -v`
Expected: all tests passed (existing 4 + new 3 = 7 service tests, plus 19 tts tests).

- [ ] **Step 5: Commit**

```bash
cd /Users/luxiao/project/ai-chat && git add ai-service/app/services/chat_service.py ai-service/tests/services/test_chat_service.py
git commit -m "feat(ai-service): integrate TTS layer into ChatServiceServicer"
```

---

### Task 8: Run full test suite and verify

- [ ] **Step 1: Run complete test suite**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/ -v`
Expected: all tests passed with no warnings.

- [ ] **Step 2: Run linter**

Run: `cd /Users/luxiao/project/ai-chat/ai-service && uv run ruff check app/`
Expected: no errors.

- [ ] **Step 3: Final commit (if any lint fixes needed)**

Only commit if lint fixes were applied.

---

## Self-Review Checklist

- [x] **Spec coverage:** Every section in the spec maps to a task. Task 2 = Section 4 (TTSConfig), Task 3 = Section 6 (SentenceSplitter), Task 4 = Section 5 (TTSClient), Task 6 = Section 7 (Proto), Task 7 = Section 8 (Servicer).
- [x] **Placeholder scan:** No TBD, TODO, "implement later", or vague steps. All code shown in full.
- [x] **Type consistency:** TTSClient.synthesize(text: str, voice_type: str) -> bytes matches across test and implementation. SentenceSplitter.add(chunk: str) -> list[str] and flush() -> str | None consistent throughout. ChatResponse field names (chunk, error, audio_chunk, sentence_text) consistent between proto, servicer code, and test assertions.
