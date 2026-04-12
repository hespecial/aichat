# Phase 3.3 - AI 服务对话编排引擎实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 LLMClient 之上构建 prompt_builder + dialogue_engine 两层对话编排核心。

**Architecture:** PromptBuilder 纯函数负责消息列表拼装，DialogueEngine 类编排调用 LLMClient.chat_stream()。同时将 LLMClient 接口简化为接收已拼装的 messages 列表，删除内部的 _build_messages 方法。

**Tech Stack:** Python 3.11+, OpenAI SDK, pytest, pytest-asyncio

**Spec:** `docs/superpowers/specs/2026-04-12-dialogue-engine-design.md`

---

## File Structure

| 文件 | 操作 | 职责 |
|------|------|------|
| `ai-service/app/core/__init__.py` | 新建 | 包导出 |
| `ai-service/app/core/prompt_builder.py` | 新建 | 消息列表拼装纯函数 |
| `ai-service/app/core/dialogue_engine.py` | 新建 | 对话编排类 |
| `ai-service/app/llm/config.py` | 修改 | 移除 max_history 字段 |
| `ai-service/app/llm/client.py` | 修改 | 简化接口，删除 _build_messages |
| `ai-service/app/llm/__init__.py` | 修改 | 更新导出 |
| `ai-service/app/main.py` | 修改 | 适配 LLMClient 新签名 |
| `ai-service/tests/core/__init__.py` | 新建 | 测试包 |
| `ai-service/tests/core/test_prompt_builder.py` | 新建 | prompt_builder 测试 |
| `ai-service/tests/core/test_dialogue_engine.py` | 新建 | dialogue_engine 测试 |
| `ai-service/tests/llm/test_client.py` | 修改 | 适配新接口 |
| `ai-service/tests/llm/test_config.py` | 修改 | 移除 max_history 相关断言 |

---

### Task 1: 创建 PromptBuilder

**Files:**
- Create: `ai-service/app/core/__init__.py`
- Create: `ai-service/app/core/prompt_builder.py`
- Create: `ai-service/tests/core/__init__.py`
- Create: `ai-service/tests/core/test_prompt_builder.py`

- [ ] **Step 1: 创建目录和包文件**

```bash
mkdir -p ai-service/app/core ai-service/tests/core
touch ai-service/app/core/__init__.py ai-service/tests/core/__init__.py
```

- [ ] **Step 2: 写 prompt_builder 测试**

Create `ai-service/tests/core/test_prompt_builder.py`:

```python
from app.core.prompt_builder import build_messages


def test_basic_assembly():
    """基本消息组装：system + history + user"""
    history = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好啊"},
    ]
    result = build_messages("你是李白", history, "今天天气如何？")
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[-1] == {"role": "user", "content": "今天天气如何？"}
    assert len(result) == 4


def test_empty_history():
    """空历史：system + user"""
    result = build_messages("你是李白", [], "你好")
    assert len(result) == 2
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[1] == {"role": "user", "content": "你好"}


def test_truncation():
    """超过 max_history 时截断旧消息"""
    history = [{"role": "user", "content": f"消息{i}"} for i in range(10)]
    result = build_messages("system", history, "最新消息", max_history=5)
    # system + max_history(5) + user_message = 7
    assert len(result) == 7
    assert result[-1] == {"role": "user", "content": "最新消息"}
    assert result[1]["content"] == "消息5"


def test_within_limit():
    """未超过 max_history 时不截断"""
    history = [
        {"role": "user", "content": "消息1"},
        {"role": "assistant", "content": "回复1"},
    ]
    result = build_messages("system", history, "消息2")
    assert len(result) == 4


def test_default_max_history():
    """默认 max_history=20"""
    history = [{"role": "user", "content": f"msg{i}"} for i in range(25)]
    result = build_messages("system", history, "new")
    # system + 20 history + user = 22
    assert len(result) == 22
```

- [ ] **Step 3: 运行测试确认失败**

Run: `cd ai-service && uv run pytest tests/core/test_prompt_builder.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.core.prompt_builder'`

- [ ] **Step 4: 实现 build_messages**

Create `ai-service/app/core/prompt_builder.py`:

```python
def build_messages(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_history: int = 20,
) -> list[dict]:
    """拼装发给 LLM 的完整消息列表。

    Args:
        system_prompt: 系统提示词（角色人设）。
        history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
        user_message: 当前用户消息。
        max_history: 保留的最近历史消息条数。

    Returns:
        完整的 messages 列表，可直接传给 LLM API。
    """
    truncated = history[-max_history:]
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(truncated)
    messages.append({"role": "user", "content": user_message})
    return messages
```

- [ ] **Step 5: 运行测试确认通过**

Run: `cd ai-service && uv run pytest tests/core/test_prompt_builder.py -v`
Expected: 5 passed

- [ ] **Step 6: 更新 core 包导出**

Write `ai-service/app/core/__init__.py`:

```python
from app.core.dialogue_engine import DialogueEngine
from app.core.prompt_builder import build_messages

__all__ = ["DialogueEngine", "build_messages"]
```

Note: DialogueEngine 尚未创建，此步会报错。先只导出 prompt_builder：

```python
from app.core.prompt_builder import build_messages

__all__ = ["build_messages"]
```

- [ ] **Step 7: 提交**

```bash
git add ai-service/app/core/__init__.py ai-service/app/core/prompt_builder.py ai-service/tests/core/__init__.py ai-service/tests/core/test_prompt_builder.py
git commit -m "feat(ai-service): add prompt builder with tests"
```

---

### Task 2: 重构 LLMClient 接口

**Files:**
- Modify: `ai-service/app/llm/config.py`
- Modify: `ai-service/app/llm/client.py`
- Modify: `ai-service/app/main.py`
- Modify: `ai-service/tests/llm/test_config.py`
- Modify: `ai-service/tests/llm/test_client.py`

- [ ] **Step 1: 更新 LLMConfig — 移除 max_history**

Edit `ai-service/app/llm/config.py`，删除 `max_history` 字段：

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseSettings):
    base_url: str = "https://api.qnaigc.com/v1"
    api_key: str
    model: str = "doubao-seed-2.0-pro"
    max_tokens: int = 2048
    temperature: float = 0.7

    model_config = SettingsConfigDict(env_prefix="LLM_", env_file=".env")
```

- [ ] **Step 2: 更新 LLMClient — 简化接口**

Edit `ai-service/app/llm/client.py`：

```python
from collections.abc import AsyncIterator

from openai import AsyncOpenAI

from app.llm.config import LLMConfig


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

    async def chat_stream(self, messages: list[dict]) -> AsyncIterator[str]:
        """流式调用，逐 chunk yield 文本片段。"""
        try:
            stream = await self._client.chat.completions.create(
                model=self._config.model,
                messages=messages,
                stream=True,
                max_tokens=self._config.max_tokens,
                temperature=self._config.temperature,
            )
            async for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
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
```

- [ ] **Step 3: 更新 test_config.py — 移除 max_history 断言**

Edit `ai-service/tests/llm/test_config.py`：

```python
import pytest
from pydantic import ValidationError

from app.llm.config import LLMConfig


def test_config_defaults(tmp_path):
    """未设置环境变量时，api_key 缺失应报错"""
    with pytest.raises(ValidationError):
        LLMConfig(_env_file=tmp_path / "nonexistent.env")


def test_config_from_env(monkeypatch):
    """通过环境变量加载配置"""
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    config = LLMConfig()
    assert config.api_key == "test-key"
    assert config.base_url == "https://api.qnaigc.com/v1"
    assert config.model == "doubao-seed-2.0-pro"
    assert config.max_tokens == 2048
    assert config.temperature == 0.7


def test_config_override(monkeypatch):
    """环境变量可覆盖默认值"""
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "custom-model")
    monkeypatch.setenv("LLM_MAX_TOKENS", "4096")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.5")
    config = LLMConfig()
    assert config.model == "custom-model"
    assert config.max_tokens == 4096
    assert config.temperature == 0.5
```

- [ ] **Step 4: 更新 test_client.py — 适配新签名**

Edit `ai-service/tests/llm/test_client.py`：

```python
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
```

- [ ] **Step 5: 运行全部 llm 测试确认通过**

Run: `cd ai-service && uv run pytest tests/llm/ -v`
Expected: 全部 passed

- [ ] **Step 6: 更新 main.py 适配新签名**

Edit `ai-service/app/main.py`：

```python
"""AI Chat Service 入口 — LLM 交互式测试"""
import asyncio

from app.llm import LLMClient, LLMConfig


async def interactive_chat():
    """交互式命令行测试：输入消息 → 流式打印回复"""
    config = LLMConfig()  # pydantic-settings 自动加载 .env
    client = LLMClient(config)

    system_prompt = "你是一个友好的AI助手，请用中文回复。"

    print(f"模型: {config.model}")
    print(f"接口: {config.base_url}")
    print("输入消息开始对话，输入 quit 退出\n")

    history: list[dict] = []

    while True:
        try:
            user_input = input("你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue
        if user_input.lower() == "quit":
            print("再见！")
            break

        messages = [{"role": "system", "content": system_prompt}] + history[-20:] + [{"role": "user", "content": user_input}]

        print("AI: ", end="", flush=True)
        full_response = ""
        try:
            async for chunk in client.chat_stream(messages):
                print(chunk, end="", flush=True)
                full_response += chunk
            print()
        except Exception as e:
            print(f"\n[错误] {e}")
            continue

        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": full_response})


def main():
    asyncio.run(interactive_chat())


if __name__ == "__main__":
    main()
```

- [ ] **Step 7: 运行全部测试确认通过**

Run: `cd ai-service && uv run pytest -v`
Expected: 全部 passed

- [ ] **Step 8: 提交**

```bash
git add ai-service/app/llm/config.py ai-service/app/llm/client.py ai-service/app/main.py ai-service/tests/llm/test_config.py ai-service/tests/llm/test_client.py
git commit -m "refactor(ai-service): simplify LLMClient interface to accept pre-built messages"
```

---

### Task 3: 创建 DialogueEngine

**Files:**
- Create: `ai-service/app/core/dialogue_engine.py`
- Create: `ai-service/tests/core/test_dialogue_engine.py`

- [ ] **Step 1: 写 dialogue_engine 测试**

Create `ai-service/tests/core/test_dialogue_engine.py`:

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd ai-service && uv run pytest tests/core/test_dialogue_engine.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.core.dialogue_engine'`

- [ ] **Step 3: 实现 DialogueEngine**

Create `ai-service/app/core/dialogue_engine.py`:

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd ai-service && uv run pytest tests/core/test_dialogue_engine.py -v`
Expected: 4 passed

- [ ] **Step 5: 更新 core 包导出**

Edit `ai-service/app/core/__init__.py`：

```python
from app.core.dialogue_engine import DialogueEngine
from app.core.prompt_builder import build_messages

__all__ = ["DialogueEngine", "build_messages"]
```

- [ ] **Step 6: 运行全部测试确认通过**

Run: `cd ai-service && uv run pytest -v`
Expected: 全部 passed

- [ ] **Step 7: 提交**

```bash
git add ai-service/app/core/__init__.py ai-service/app/core/dialogue_engine.py ai-service/tests/core/test_dialogue_engine.py
git commit -m "feat(ai-service): add dialogue engine with tests"
```

---

### Task 4: 最终验证和文档更新

**Files:**
- Modify: `ai-service/CLAUDE.md`
- Modify: `CLAUDE.md`

- [ ] **Step 1: 运行全部测试 + ruff 检查**

Run:
```bash
cd ai-service && uv run pytest -v
cd ai-service && uv run ruff check app/ tests/
```
Expected: 测试全部通过，ruff 无报错

- [ ] **Step 2: 更新 ai-service/CLAUDE.md 模块进展**

将 dialogue 模块状态从 `⬜ 未开始` 改为 `✅ 完成`，添加简短说明。

- [ ] **Step 3: 更新根 CLAUDE.md 当前进展**

在 Phase 3.2 下方添加 Phase 3.3 完成项：
- `[x] Phase 3.3 - AI 服务对话编排引擎`
- `[x] prompt_builder（消息列表拼装纯函数）`
- `[x] dialogue_engine（流式对话编排类）`
- `[x] LLMClient 接口简化（接收 pre-built messages）`

将 `**下一步：**` 更新为 `Phase 3.4 - server/ws`

- [ ] **Step 4: 提交**

```bash
git add ai-service/CLAUDE.md CLAUDE.md
git commit -m "docs: update progress for Phase 3.3 completion"
```
