# Phase 3.2 - LLM 适配层实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 ai-service 实现 LLM 适配层，封装七牛云 AI 推理 API（OpenAI SDK 兼容），提供流式和非流式对话能力。

**Architecture:** 精简适配器模式，单个 `LLMClient` 类封装 OpenAI SDK 调用。配置通过 pydantic-settings 从 `.env` 加载。上下文管理采用固定窗口截断（最近 20 条）。本模块不涉及 gRPC、prompt 模板、tool calling。

**Tech Stack:** Python 3.11+ / uv / OpenAI SDK / pydantic-settings / pytest + pytest-asyncio

**Spec:** `docs/superpowers/specs/2026-04-12-llm-adapter-design.md`

---

## File Map

| Action | File | Responsibility |
|--------|------|----------------|
| Create | `ai-service/app/llm/__init__.py` | 导出 LLMClient, LLMConfig |
| Create | `ai-service/app/llm/config.py` | LLMConfig 配置类 |
| Create | `ai-service/app/llm/client.py` | LLMClient 核心类（chat, chat_stream, 错误处理） |
| Modify | `ai-service/app/main.py` | 交互式测试入口 |
| Create | `ai-service/.env.example` | 配置模板 |
| Create | `ai-service/tests/__init__.py` | 测试包 |
| Create | `ai-service/tests/llm/__init__.py` | 测试包 |
| Create | `ai-service/tests/llm/test_config.py` | 配置测试 |
| Create | `ai-service/tests/llm/test_client.py` | 客户端测试 |

---

### Task 1: 项目基础设施搭建

**Files:**
- Create: `ai-service/app/llm/__init__.py`
- Create: `ai-service/tests/__init__.py`
- Create: `ai-service/tests/llm/__init__.py`
- Create: `ai-service/.env.example`

- [ ] **Step 1: 创建目录和空文件**

```bash
cd /Users/luxiao/project/ai-chat/ai-service
mkdir -p app/llm tests/llm
touch app/llm/__init__.py tests/__init__.py tests/llm/__init__.py
```

- [ ] **Step 2: 创建 .env.example**

```bash
cat > .env.example << 'EOF'
LLM_API_KEY=your-qiniu-api-key
LLM_BASE_URL=https://api.qnaigc.com/v1
LLM_MODEL=doubao-seed-2.0-pro
EOF
```

- [ ] **Step 3: 确认依赖已安装**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv sync
```

Expected: 依赖安装成功，无报错。

- [ ] **Step 4: 验证 pytest 可用**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest --version
```

Expected: pytest 版本号输出。

- [ ] **Step 5: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/app/llm/__init__.py ai-service/tests/__init__.py ai-service/tests/llm/__init__.py ai-service/.env.example
git commit -m "chore(ai-service): scaffold llm module and test directories"
```

---

### Task 2: LLMConfig 配置模块

**Files:**
- Create: `ai-service/app/llm/config.py`
- Create: `ai-service/tests/llm/test_config.py`

- [ ] **Step 1: 写失败测试**

创建 `ai-service/tests/llm/test_config.py`：

```python
import os
import pytest
from pydantic import ValidationError

from app.llm.config import LLMConfig


def test_config_defaults(monkeypatch):
    """未设置环境变量时，api_key 缺失应报错"""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(ValidationError):
        LLMConfig()


def test_config_from_env(monkeypatch):
    """通过环境变量加载配置"""
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    config = LLMConfig()
    assert config.api_key == "test-key"
    assert config.base_url == "https://api.qnaigc.com/v1"
    assert config.model == "doubao-seed-2.0-pro"
    assert config.max_tokens == 2048
    assert config.temperature == 0.7
    assert config.max_history == 20


def test_config_override(monkeypatch):
    """环境变量可覆盖默认值"""
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "custom-model")
    monkeypatch.setenv("LLM_MAX_TOKENS", "4096")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.5")
    monkeypatch.setenv("LLM_MAX_HISTORY", "10")
    config = LLMConfig()
    assert config.model == "custom-model"
    assert config.max_tokens == 4096
    assert config.temperature == 0.5
    assert config.max_history == 10
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_config.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.llm.config'`

- [ ] **Step 3: 实现 config.py**

创建 `ai-service/app/llm/config.py`：

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseSettings):
    base_url: str = "https://api.qnaigc.com/v1"
    api_key: str
    model: str = "doubao-seed-2.0-pro"
    max_tokens: int = 2048
    temperature: float = 0.7
    max_history: int = 20

    model_config = SettingsConfigDict(env_prefix="LLM_")
```

- [ ] **Step 4: 运行测试确认通过**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_config.py -v
```

Expected: 3 tests PASSED

- [ ] **Step 5: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/app/llm/config.py ai-service/tests/llm/test_config.py
git commit -m "feat(ai-service): add LLMConfig with pydantic-settings"
```

---

### Task 3: LLMClient 骨架 + 消息组装

**Files:**
- Create: `ai-service/app/llm/client.py`
- Create: `ai-service/tests/llm/test_client.py`

- [ ] **Step 1: 写失败测试 — 消息组装与截断**

创建 `ai-service/tests/llm/test_client.py`：

```python
import pytest

from app.llm.config import LLMConfig
from app.llm.client import LLMClient


@pytest.fixture
def config(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MAX_HISTORY", "5")
    return LLMConfig()


@pytest.fixture
def client(config):
    return LLMClient(config)


def test_build_messages_basic(client):
    """基本消息组装"""
    messages = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好啊"},
    ]
    result = client._build_messages("你是李白", messages, "今天天气如何？")
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[-1] == {"role": "user", "content": "今天天气如何？"}
    assert len(result) == 4


def test_build_messages_empty_history(client):
    """空历史"""
    result = client._build_messages("你是李白", [], "你好")
    assert len(result) == 2
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[1] == {"role": "user", "content": "你好"}


def test_build_messages_truncation(client):
    """超过 max_history 时截断旧消息"""
    messages = [
        {"role": "user", "content": f"消息{i}"}
        for i in range(10)
    ]
    result = client._build_messages("system", messages, "最新消息")
    # system + max_history(5) + user_message = 7
    assert len(result) == 7
    assert result[-1] == {"role": "user", "content": "最新消息"}
    # 截断后应保留消息5-9（最近5条）
    assert result[1]["content"] == "消息5"


def test_build_messages_within_limit(client):
    """未超过 max_history 时不截断"""
    messages = [
        {"role": "user", "content": "消息1"},
        {"role": "assistant", "content": "回复1"},
    ]
    result = client._build_messages("system", messages, "消息2")
    assert len(result) == 4
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.llm.client'`

- [ ] **Step 3: 实现 client.py 骨架（含 _build_messages）**

创建 `ai-service/app/llm/client.py`：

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

    def _build_messages(
        self,
        system_prompt: str,
        history: list[dict],
        user_message: str,
    ) -> list[dict]:
        truncated = history[-self._config.max_history :]
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(truncated)
        messages.append({"role": "user", "content": user_message})
        return messages

    async def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> str:
        raise NotImplementedError

    async def chat_stream(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> AsyncIterator[str]:
        raise NotImplementedError
```

- [ ] **Step 4: 运行测试确认通过**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py -v
```

Expected: 4 tests PASSED

- [ ] **Step 5: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/app/llm/client.py ai-service/tests/llm/test_client.py
git commit -m "feat(ai-service): add LLMClient skeleton with message assembly"
```

---

### Task 4: 实现 chat() 非流式对话

**Files:**
- Modify: `ai-service/app/llm/client.py`
- Modify: `ai-service/tests/llm/test_client.py`

- [ ] **Step 1: 写失败测试**

追加到 `ai-service/tests/llm/test_client.py`：

```python
from unittest.mock import AsyncMock, patch
from openai import APIConnectionError


@pytest.mark.asyncio
async def test_chat_returns_content(client):
    """chat() 返回完整回复文本"""
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "我是李白，诗仙在此！"

    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock, return_value=mock_response):
        result = await client.chat("你是李白", [], "你好")
    assert result == "我是李白，诗仙在此！"


@pytest.mark.asyncio
async def test_chat_passes_correct_params(client):
    """chat() 传递正确参数给 OpenAI SDK"""
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock()]
    mock_response.choices[0].message.content = "ok"

    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock, return_value=mock_response) as mock_create:
        await client.chat("system prompt", [{"role": "user", "content": "hi"}], "hello")
        mock_create.assert_called_once()
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["model"] == "doubao-seed-2.0-pro"
        assert call_kwargs["stream"] is False
        assert call_kwargs["max_tokens"] == 2048
        assert call_kwargs["temperature"] == 0.7
        # 消息组装：system + 1 history + user = 3
        assert len(call_kwargs["messages"]) == 3
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py::test_chat_returns_content -v
```

Expected: FAIL — `NotImplementedError`

- [ ] **Step 3: 实现 chat()**

编辑 `ai-service/app/llm/client.py`，替换 `chat` 方法：

```python
    async def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> str:
        formatted = self._build_messages(system_prompt, messages, user_message)
        try:
            response = await self._client.chat.completions.create(
                model=self._config.model,
                messages=formatted,
                stream=False,
                max_tokens=self._config.max_tokens,
                temperature=self._config.temperature,
            )
            return response.choices[0].message.content
        except Exception as e:
            raise self._handle_error(e) from e
```

同时在 `LLMClient` 类中添加错误处理方法：

```python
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

- [ ] **Step 4: 运行测试确认通过**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py -v
```

Expected: 6 tests PASSED

- [ ] **Step 5: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/app/llm/client.py ai-service/tests/llm/test_client.py
git commit -m "feat(ai-service): implement chat() non-streaming method"
```

---

### Task 5: 实现 chat_stream() 流式对话

**Files:**
- Modify: `ai-service/app/llm/client.py`
- Modify: `ai-service/tests/llm/test_client.py`

- [ ] **Step 1: 写失败测试**

追加到 `ai-service/tests/llm/test_client.py`：

```python
import asyncio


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

    with patch.object(client._client.chat.completions, "create", side_effect=mock_stream):
        result = []
        async for text in client.chat_stream("system", [], "你好"):
            result.append(text)
    assert result == ["你", "好", "！"]


@pytest.mark.asyncio
async def test_chat_stream_passes_correct_params(client):
    """chat_stream() 传递 stream=True"""
    async def mock_stream(**kwargs):
        yield _make_chunk("ok")

    with patch.object(client._client.chat.completions, "create", side_effect=mock_stream) as mock_create:
        async for _ in client.chat_stream("system", [], "hi"):
            break
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["stream"] is True
        assert call_kwargs["model"] == "doubao-seed-2.0-pro"
```

- [ ] **Step 2: 运行测试确认失败**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py::test_chat_stream_yields_chunks -v
```

Expected: FAIL — `NotImplementedError`

- [ ] **Step 3: 实现 chat_stream()**

编辑 `ai-service/app/llm/client.py`，替换 `chat_stream` 方法：

```python
    async def chat_stream(
        self,
        system_prompt: str,
        messages: list[dict],
        user_message: str,
    ) -> AsyncIterator[str]:
        formatted = self._build_messages(system_prompt, messages, user_message)
        try:
            stream = await self._client.chat.completions.create(
                model=self._config.model,
                messages=formatted,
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
```

- [ ] **Step 4: 运行测试确认通过**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py -v
```

Expected: 8 tests PASSED

- [ ] **Step 5: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/app/llm/client.py ai-service/tests/llm/test_client.py
git commit -m "feat(ai-service): implement chat_stream() streaming method"
```

---

### Task 6: 错误处理测试

**Files:**
- Modify: `ai-service/tests/llm/test_client.py`

- [ ] **Step 1: 写错误处理测试**

追加到 `ai-service/tests/llm/test_client.py`：

```python
from openai import AuthenticationError, RateLimitError, APITimeoutError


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
            await client.chat("system", [], "hi")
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
            await client.chat("system", [], "hi")
        assert exc_info.value.retryable is True


@pytest.mark.asyncio
async def test_chat_timeout_error(client):
    """APITimeoutError → LLMError(retryable=True)"""
    with patch.object(client._client.chat.completions, "create", new_callable=AsyncMock,
                      side_effect=APITimeoutError(
                          message="Request timed out",
                          request=AsyncMock(),
                      )):
        with pytest.raises(LLMError) as exc_info:
            await client.chat("system", [], "hi")
        assert exc_info.value.retryable is True
```

注意：需要在文件顶部添加导入。确认 `LLMError` 已在文件顶部导入：

```python
from app.llm.client import LLMClient, LLMError
```

- [ ] **Step 2: 运行全部测试**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/test_client.py -v
```

Expected: 11 tests PASSED

- [ ] **Step 3: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/tests/llm/test_client.py
git commit -m "test(ai-service): add error handling tests for LLMClient"
```

---

### Task 7: __init__.py 导出 + main.py 交互式测试

**Files:**
- Modify: `ai-service/app/llm/__init__.py`
- Modify: `ai-service/app/main.py`

- [ ] **Step 1: 更新 llm/__init__.py**

写入 `ai-service/app/llm/__init__.py`：

```python
from app.llm.client import LLMClient, LLMError
from app.llm.config import LLMConfig

__all__ = ["LLMClient", "LLMConfig", "LLMError"]
```

- [ ] **Step 2: 改造 main.py**

写入 `ai-service/app/main.py`：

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

        print("AI: ", end="", flush=True)
        full_response = ""
        try:
            async for chunk in client.chat_stream(system_prompt, history, user_input):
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

注意：pydantic-settings 内置 `.env` 文件支持，无需额外安装 python-dotenv。需在 `LLMConfig` 中启用 `env_file`：

编辑 `ai-service/app/llm/config.py`，在 `model_config` 中添加：

```python
    model_config = SettingsConfigDict(env_prefix="LLM_", env_file=".env")
```

- [ ] **Step 3: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/app/llm/__init__.py ai-service/app/main.py ai-service/pyproject.toml
git commit -m "feat(ai-service): add interactive test entry for LLM module"
```

---

### Task 8: 端到端手动验证

**前置条件：** 需要有效的七牛云 API Key

- [ ] **Step 1: 创建 .env 文件**

```bash
cd /Users/luxiao/project/ai-chat/ai-service
cp .env.example .env
```

编辑 `.env`，填入真实的 `LLM_API_KEY`。

- [ ] **Step 2: 运行交互式测试**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run python -m app.main
```

Expected:
- 打印模型和接口信息
- 输入消息后，AI 流式回复
- 输入 `quit` 退出

- [ ] **Step 3: 运行全部单元测试确认无回归**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/ -v
```

Expected: 14 tests PASSED（11 client + 3 config）

- [ ] **Step 4: 更新 CLAUDE.md 进展**

编辑 `ai-service/CLAUDE.md`，将 llm 模块状态从 `⬜ 未开始` 更新为 `✅ 完成`：

```markdown
| llm | ✅ 完成 | LLM 适配层（七牛云 doubao-seed-2.0-pro） |
```

编辑 `CLAUDE.md`（根目录），在已完成列表中追加：

```markdown
- [x] Phase 3.2 - AI 服务 LLM 适配层
  - [x] LLMConfig 配置管理（pydantic-settings + .env）
  - [x] LLMClient 核心（chat 非流式 + chat_stream 流式）
  - [x] 固定窗口上下文截断（max_history=20）
  - [x] 错误处理（LLMError + retryable 标记）
  - [x] 交互式命令行测试入口
```

更新下一步：

```markdown
**下一步：** Phase 3.3 - AI 服务对话编排引擎
```

- [ ] **Step 5: 提交**

```bash
cd /Users/luxiao/project/ai-chat
git add ai-service/CLAUDE.md CLAUDE.md
git commit -m "docs: update progress for Phase 3.2 completion"
```
