# Phase 5.1 工具技能系统实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让拥有技能的角色（如诸葛亮）在对话中通过 LLM Function Calling 自动调用外部工具（天气、新闻），将结果以角色语气融入回复。

**Architecture:** Go Server 将角色 skills 列表通过 gRPC 传给 ai-service。ai-service 的 LLM Client 支持 OpenAI tools 参数，Dialogue Engine 在流式输出中检测 tool_call 并调用工具函数，结果回传 LLM 生成最终回复。前端无改动。

**Tech Stack:** Python 3.11+ / uv / OpenAI SDK (function calling) / httpx (天气+新闻 API) / gRPC / Go-Zero

**Spec:** `docs/superpowers/specs/2026-04-18-tool-skill-system-design.md`

---

## Task 1: 创建 Tools 模块骨架 + 配置

**Files:**
- Create: `ai-service/app/tools/__init__.py`
- Create: `ai-service/app/tools/config.py`
- Modify: `ai-service/.env`

- [ ] **Step 1: 创建 tools 包**

```python
# ai-service/app/tools/__init__.py
```

空文件，仅声明包。

- [ ] **Step 2: 创建 config.py**

```python
# ai-service/app/tools/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class ToolsConfig(BaseSettings):
    weather_api_url: str = "https://restapi.amap.com/v3/weather/weatherInfo"
    weather_api_key: str = ""
    news_api_url: str = "https://v2.xxapi.cn/api/baiduhot"

    model_config = SettingsConfigDict(
        env_prefix="TOOLS_", env_file=".env", extra="ignore"
    )
```

- [ ] **Step 3: 更新 .env 添加 TOOLS_ 配置**

在 `ai-service/.env` 末尾追加：

```
TOOLS_WEATHER_API_KEY=0b0ef2a21612b2542f2f0bbab9fc82ad
```

- [ ] **Step 4: 验证配置加载**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "from app.tools.config import ToolsConfig; c = ToolsConfig(); print(c.weather_api_url, c.weather_api_key)"`
预期: 输出 URL 和 API key

- [ ] **Step 5: 提交**

```bash
git add ai-service/app/tools/__init__.py ai-service/app/tools/config.py ai-service/.env
git commit -m "feat(ai-service): add tools module skeleton and config"
```

---

## Task 2: 城市名→adcode 映射表

**Files:**
- Create: `ai-service/app/tools/city_adcode.py`

- [ ] **Step 1: 创建城市映射表**

创建 `ai-service/app/tools/city_adcode.py`，内容为 337 个市级城市的名称到高德 adcode 映射字典，以及一个 `resolve_adcode(city_name: str) -> str | None` 查找函数：

```python
"""市级城市名 → 高德行政区划编码（adcode）映射表。

数据来源：高德行政区划编码表，共 337 个市级条目（4 直辖市 + 333 地级市/州/盟/地区）。
"""


CITY_ADCODE: dict[str, str] = {
    "北京市": "110000",
    "天津市": "120000",
    "石家庄市": "130100",
    "唐山市": "130200",
    ...完整 337 条数据...
}


def resolve_adcode(city_name: str) -> str | None:
    """将城市名解析为高德 adcode。

    支持精确匹配（如"北京市"）和去"市"后匹配（如"北京"→"北京市"）。
    """
    if city_name in CITY_ADCODE:
        return CITY_ADCODE[city_name]
    # 尝试加"市"后匹配
    if not city_name.endswith("市"):
        candidate = city_name + "市"
        if candidate in CITY_ADCODE:
            return CITY_ADCODE[candidate]
    return None
```

- [ ] **Step 2: 验证映射表**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "from app.tools.city_adcode import resolve_adcode; print(resolve_adcode('北京')); print(resolve_adcode('北京市')); print(resolve_adcode('深圳')); print(resolve_adcode('不存在的城市'))"`
预期: `110000`, `110000`, `440300`, `None`

- [ ] **Step 3: 提交**

```bash
git add ai-service/app/tools/city_adcode.py
git commit -m "feat(ai-service): add city name to adcode mapping table"
```

---

## Task 3: 天气工具 (weather.py)

**Files:**
- Create: `ai-service/app/tools/weather.py`

- [ ] **Step 1: 实现天气工具**

```python
"""天气工具：调用高德天气 API 查询实时天气。"""

import logging

import httpx

from app.tools.city_adcode import resolve_adcode
from app.tools.config import ToolsConfig

logger = logging.getLogger(__name__)


async def query_weather(city: str, config: ToolsConfig | None = None) -> str:
    """查询指定城市的实时天气。

    Args:
        city: 城市名称，如"北京"、"上海市"。
        config: 工具配置，默认自动加载。

    Returns:
        格式化的天气文本，或错误提示。
    """
    if config is None:
        config = ToolsConfig()

    adcode = resolve_adcode(city)
    if adcode is None:
        return f"未找到城市「{city}」的天气信息，请尝试使用完整的城市名称。"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                config.weather_api_url,
                params={"key": config.weather_api_key, "city": adcode},
            )
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as e:
        logger.warning("Weather API request failed: %s", e)
        return "天气查询暂时不可用，请稍后再试。"

    if data.get("status") != "1" or not data.get("lives"):
        logger.warning("Weather API unexpected response: %s", data)
        return "天气查询暂时不可用，请稍后再试。"

    live = data["lives"][0]
    return (
        f"{live['province']}{live['city']}，"
        f"{live['weather']}，"
        f"{live['temperature_float']}°C，"
        f"{live['winddirection']}风 {live['windpower']}级，"
        f"湿度 {live['humidity']}%，"
        f"数据更新时间 {live['reporttime']}"
    )
```

- [ ] **Step 2: 手动验证（可选，需要网络）**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "
import asyncio
from app.tools.weather import query_weather
result = asyncio.run(query_weather('北京'))
print(result)
"`
预期: 输出北京市天气信息字符串

- [ ] **Step 3: 提交**

```bash
git add ai-service/app/tools/weather.py
git commit -m "feat(ai-service): add weather tool with Amap API"
```

---

## Task 4: 新闻工具 (news.py)

**Files:**
- Create: `ai-service/app/tools/news.py`

- [ ] **Step 1: 实现新闻工具**

```python
"""新闻工具：调用百度热搜 API 获取热门新闻。"""

import logging

import httpx

from app.tools.config import ToolsConfig

logger = logging.getLogger(__name__)


async def query_news(config: ToolsConfig | None = None) -> str:
    """获取当前百度热搜 Top 5。

    Args:
        config: 工具配置，默认自动加载。

    Returns:
        格式化的热搜文本，或错误提示。
    """
    if config is None:
        config = ToolsConfig()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(config.news_api_url)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as e:
        logger.warning("News API request failed: %s", e)
        return "新闻查询暂时不可用，请稍后再试。"

    if data.get("code") != 200 or not data.get("data"):
        logger.warning("News API unexpected response: %s", data)
        return "新闻查询暂时不可用，请稍后再试。"

    items = data["data"][:5]
    lines = [f"{i + 1}. {item['title']}" for i, item in enumerate(items)]
    return "\n".join(lines)
```

- [ ] **Step 2: 手动验证（可选，需要网络）**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "
import asyncio
from app.tools.news import query_news
result = asyncio.run(query_news())
print(result)
"`
预期: 输出 5 条热搜标题

- [ ] **Step 3: 提交**

```bash
git add ai-service/app/tools/news.py
git commit -m "feat(ai-service): add news tool with Baidu hot search API"
```

---

## Task 5: 工具注册表 (registry.py)

**Files:**
- Create: `ai-service/app/tools/registry.py`

- [ ] **Step 1: 实现工具注册表**

```python
"""工具注册表：管理 OpenAI tools 定义和工具执行分发。"""

from app.tools import news, weather


def get_tools_definitions(skill_ids: list[str]) -> list[dict]:
    """根据角色的技能 ID 列表返回对应的 OpenAI tools 定义。

    Args:
        skill_ids: 技能 ID 列表，如 ["weather", "news"]。

    Returns:
        OpenAI tools 参数格式的列表。
    """
    all_tools: dict[str, dict] = {
        "weather": {
            "type": "function",
            "function": {
                "name": "weather",
                "description": "查询指定城市的实时天气信息。当用户询问天气相关问题时使用此技能。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称，如北京、上海、成都",
                        }
                    },
                    "required": ["city"],
                },
            },
        },
        "news": {
            "type": "function",
            "function": {
                "name": "news",
                "description": "获取当前的热门新闻榜单。当用户询问热点、新闻相关问题时使用此技能。",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
    }

    return [all_tools[sid] for sid in skill_ids if sid in all_tools]


async def execute_tool(name: str, arguments: dict) -> str:
    """执行工具调用。

    Args:
        name: 工具名称，如 "weather" 或 "news"。
        arguments: 工具参数，如 {"city": "北京"}。

    Returns:
        工具执行结果文本。

    Raises:
        ValueError: 未知工具名。
    """
    if name == "weather":
        return await weather.query_weather(arguments["city"])
    if name == "news":
        return await news.query_news()
    raise ValueError(f"Unknown tool: {name}")
```

- [ ] **Step 2: 验证注册表**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -c "
from app.tools.registry import get_tools_definitions
defs = get_tools_definitions(['weather', 'news'])
print(f'Tools count: {len(defs)}')
print(f'Weather name: {defs[0][\"function\"][\"name\"]}')
print(f'News name: {defs[1][\"function\"][\"name\"]}')

# 空 skills 应返回空列表
assert get_tools_definitions([]) == []
# 未知 skill 应被忽略
assert get_tools_definitions(['unknown']) == []
print('All assertions passed')
"`
预期: 输出工具数量和名称，断言通过

- [ ] **Step 3: 提交**

```bash
git add ai-service/app/tools/registry.py
git commit -m "feat(ai-service): add tool registry with definitions and dispatch"
```

---

## Task 6: LLM Client 改造 — 支持 tools 参数和 StreamEvent

**Files:**
- Modify: `ai-service/app/llm/client.py`

- [ ] **Step 1: 改造 chat_stream 支持 tools 参数**

将 `ai-service/app/llm/client.py` 完整替换为：

```python
"""LLM 客户端：封装 OpenAI SDK 的 chat 和 chat_stream 调用。"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

from openai import AsyncOpenAI

from app.llm.config import LLMConfig


@dataclass
class TextChunk:
    """LLM 文本输出片段。"""
    content: str


@dataclass
class ToolCallInfo:
    """LLM 工具调用指令。"""
    id: str
    name: str
    arguments: str  # JSON 字符串


StreamEvent = TextChunk | ToolCallInfo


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

    async def chat_stream(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AsyncIterator[StreamEvent]:
        """流式调用，yield StreamEvent（TextChunk 或 ToolCallInfo）。

        Args:
            messages: OpenAI 消息列表。
            tools: OpenAI tools 定义列表，None 表示不使用工具。
        """
        try:
            kwargs: dict = {
                "model": self._config.model,
                "messages": messages,
                "stream": True,
                "max_tokens": self._config.max_tokens,
                "temperature": self._config.temperature,
            }
            if tools:
                kwargs["tools"] = tools

            stream = await self._client.chat.completions.create(**kwargs)

            # 累积 tool_call 分片
            tool_calls_acc: dict[int, dict] = {}

            async for chunk in stream:
                delta = chunk.choices[0].delta

                # 处理文本内容
                if delta.content:
                    yield TextChunk(content=delta.content)

                # 处理 tool_call 分片
                if delta.tool_calls:
                    for tc_delta in delta.tool_calls:
                        idx = tc_delta.index
                        if idx not in tool_calls_acc:
                            tool_calls_acc[idx] = {
                                "id": "",
                                "name": "",
                                "arguments": "",
                            }
                        if tc_delta.id:
                            tool_calls_acc[idx]["id"] = tc_delta.id
                        if tc_delta.function:
                            if tc_delta.function.name:
                                tool_calls_acc[idx]["name"] += tc_delta.function.name
                            if tc_delta.function.arguments:
                                tool_calls_acc[idx]["arguments"] += tc_delta.function.arguments

            # 流结束后 yield 完整的 tool_calls
            for idx in sorted(tool_calls_acc):
                tc = tool_calls_acc[idx]
                yield ToolCallInfo(
                    id=tc["id"],
                    name=tc["name"],
                    arguments=tc["arguments"],
                )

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

- [ ] **Step 2: 验证现有测试仍通过**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/ -v`
预期: 所有测试通过。注意现有测试中 `chat_stream` yield 的是 `str`，现在 yield 的是 `TextChunk`，需要确认兼容性。

**如果测试失败**：现有测试中 `async for text in client.chat_stream(messages)` 需改为 `async for event in client.chat_stream(messages): text = event.content`。需同步更新 `tests/llm/test_client.py` 中的断言。

- [ ] **Step 3: 更新现有 LLM 测试以适配 StreamEvent**

更新 `ai-service/tests/llm/test_client.py`：

1. `_make_chunk` 不变
2. `test_chat_stream_yields_chunks`: 收集 `TextChunk` 对象
3. `test_chat_stream_passes_correct_params`: 遍历时取 `event.content`
4. 新增 `test_chat_stream_with_tools`: 验证 `tools` 参数透传
5. 新增 `test_chat_stream_yields_tool_call`: 验证 `ToolCallInfo` yield

关键改动 — mock 需同时支持 `delta.content` 和 `delta.tool_calls`：

```python
def _make_tool_call_chunk(
    index: int, tc_id: str | None = None,
    name: str | None = None, arguments: str | None = None,
) -> AsyncMock:
    """构造模拟的 tool_call stream chunk。"""
    chunk = AsyncMock()
    chunk.choices = [AsyncMock()]
    chunk.choices[0].delta = AsyncMock()
    chunk.choices[0].delta.content = None
    tc_delta = AsyncMock()
    tc_delta.index = index
    tc_delta.id = tc_id
    tc_delta.function = AsyncMock()
    tc_delta.function.name = name
    tc_delta.function.arguments = arguments
    chunk.choices[0].delta.tool_calls = [tc_delta]
    return chunk
```

将 `test_chat_stream_yields_chunks` 中 `result.append(text)` 改为：

```python
result = []
async for event in client.chat_stream(messages):
    assert isinstance(event, TextChunk)
    result.append(event.content)
assert result == ["你", "好", "！"]
```

新增测试：

```python
@pytest.mark.asyncio
async def test_chat_stream_yields_tool_call(client):
    """chat_stream() yield ToolCallInfo"""
    chunks = [
        _make_tool_call_chunk(0, tc_id="call_123", name="weather", arguments='{"ci'),
        _make_tool_call_chunk(0, tc_id=None, name=None, arguments='ty": "北京"}'),
    ]

    async def mock_stream(**kwargs):
        for chunk in chunks:
            yield chunk

    async def mock_create_fn(**kwargs):
        return mock_stream(**kwargs)

    with patch.object(client._client.chat.completions, "create", side_effect=mock_create_fn):
        events = []
        async for event in client.chat_stream(messages=[{"role": "user", "content": "hi"}], tools=[{"type": "function", "function": {"name": "weather"}}]):
            events.append(event)

    assert len(events) == 1
    assert isinstance(events[0], ToolCallInfo)
    assert events[0].id == "call_123"
    assert events[0].name == "weather"
    assert events[0].arguments == '{"city": "北京"}'


@pytest.mark.asyncio
async def test_chat_stream_passes_tools_param(client):
    """chat_stream() 透传 tools 参数"""
    async def mock_stream(**kwargs):
        yield _make_chunk("ok")

    async def mock_create_fn(**kwargs):
        return mock_stream(**kwargs)

    tools = [{"type": "function", "function": {"name": "weather"}}]
    with patch.object(client._client.chat.completions, "create", side_effect=mock_create_fn) as mock_create:
        async for _ in client.chat_stream(messages=[{"role": "user", "content": "hi"}], tools=tools):
            break
        call_kwargs = mock_create.call_args.kwargs
        assert call_kwargs["tools"] == tools
```

- [ ] **Step 4: 运行测试确认全部通过**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/llm/ -v`
预期: 全部通过

- [ ] **Step 5: 提交**

```bash
git add ai-service/app/llm/client.py ai-service/tests/llm/test_client.py
git commit -m "feat(ai-service): extend LLM client to support tools parameter and StreamEvent"
```

---

## Task 7: Prompt Builder 改造 — 追加技能提示

**Files:**
- Modify: `ai-service/app/core/prompt_builder.py`

- [ ] **Step 1: 扩展 build_messages 支持 skills 参数**

将 `ai-service/app/core/prompt_builder.py` 替换为：

```python
"""消息拼装：构建发给 LLM 的完整消息列表。"""

from app.tools.registry import get_tools_definitions


def _build_skill_prompt(skill_ids: list[str]) -> str:
    """根据技能 ID 列表生成技能提示文本。"""
    definitions = get_tools_definitions(skill_ids)
    if not definitions:
        return ""

    lines = ["你拥有以下技能，可以在对话中使用："]
    for tool_def in definitions:
        func = tool_def["function"]
        lines.append(f"- {func['name']}：{func['description']}")
    lines.append("使用技能时，请用角色语气自然地将结果融入对话中，不要提及\"工具\"或\"API\"。")
    return "\n".join(lines)


def build_messages(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_history: int = 20,
    skills: list[str] | None = None,
) -> list[dict]:
    """拼装发给 LLM 的完整消息列表。

    Args:
        system_prompt: 系统提示词（角色人设）。
        history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
        user_message: 当前用户消息。
        max_history: 保留的最近历史消息条数。
        skills: 角色技能 ID 列表，如 ["weather", "news"]。

    Returns:
        完整的 messages 列表，可直接传给 LLM API。
    """
    prompt = system_prompt
    if skills:
        skill_prompt = _build_skill_prompt(skills)
        if skill_prompt:
            prompt = f"{system_prompt}\n\n{skill_prompt}"

    truncated = history[-max_history:]
    messages = [{"role": "system", "content": prompt}]
    messages.extend(truncated)
    messages.append({"role": "user", "content": user_message})
    return messages
```

- [ ] **Step 2: 更新 prompt_builder 测试**

更新 `ai-service/tests/core/test_prompt_builder.py`，追加 skills 相关测试：

```python
from unittest.mock import patch


def test_no_skills_leaves_prompt_unchanged():
    """skills=None 时不追加技能提示"""
    result = build_messages("你是李白", [], "你好", skills=None)
    assert result[0]["content"] == "你是李白"


def test_empty_skills_leaves_prompt_unchanged():
    """skills=[] 时不追加技能提示"""
    result = build_messages("你是李白", [], "你好", skills=[])
    assert result[0]["content"] == "你是李白"


@patch("app.core.prompt_builder.get_tools_definitions")
def test_skills_appended_to_system_prompt(mock_get_defs):
    """skills 非空时追加技能提示到 system_prompt"""
    mock_get_defs.return_value = [
        {"type": "function", "function": {"name": "weather", "description": "查询天气"}},
        {"type": "function", "function": {"name": "news", "description": "查询新闻"}},
    ]
    result = build_messages("你是诸葛亮", [], "今天天气如何？", skills=["weather", "news"])
    prompt = result[0]["content"]
    assert prompt.startswith("你是诸葛亮")
    assert "weather" in prompt
    assert "news" in prompt
    assert "角色语气" in prompt
    mock_get_defs.assert_called_once_with(["weather", "news"])
```

- [ ] **Step 3: 运行测试**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/core/test_prompt_builder.py -v`
预期: 全部通过

- [ ] **Step 4: 提交**

```bash
git add ai-service/app/core/prompt_builder.py ai-service/tests/core/test_prompt_builder.py
git commit -m "feat(ai-service): extend prompt builder to append skill prompts"
```

---

## Task 8: Dialogue Engine 改造 — 工具调用循环

**Files:**
- Modify: `ai-service/app/core/dialogue_engine.py`

- [ ] **Step 1: 改造 DialogueEngine.chat_stream**

将 `ai-service/app/core/dialogue_engine.py` 替换为：

```python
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
```

- [ ] **Step 2: 更新 dialogue_engine 测试**

更新 `ai-service/tests/core/test_dialogue_engine.py`。现有测试中 `mock_client.chat_stream` return_value 是 yield `str` 的生成器，现在需要 yield `TextChunk`。

关键改动 — 现有 `fake_stream` 改为 yield `TextChunk`：

```python
from app.llm.client import TextChunk, ToolCallInfo

# 现有测试的 fake_stream 更新
async def fake_stream(messages, tools=None):
    yield TextChunk(content="你")
    yield TextChunk(content="好")
```

更新 `mock_client.chat_stream = MagicMock(return_value=fake_stream())` 后的断言。

新增测试 — 工具调用场景：

```python
@pytest.mark.asyncio
async def test_chat_stream_with_tool_call(mock_client):
    """技能场景：LLM 返回 tool_call → 执行工具 → 二次请求 → yield 文本"""
    from unittest.mock import patch, AsyncMock

    tc = ToolCallInfo(id="call_1", name="weather", arguments='{"city": "北京"}')

    # 第一次流：yield ToolCallInfo
    async def first_stream(messages, tools=None):
        yield tc

    # 第二次流：yield 文本
    async def second_stream(messages, tools=None):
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
```

- [ ] **Step 3: 运行测试**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/core/ -v`
预期: 全部通过

- [ ] **Step 4: 提交**

```bash
git add ai-service/app/core/dialogue_engine.py ai-service/tests/core/test_dialogue_engine.py
git commit -m "feat(ai-service): extend dialogue engine with tool call loop"
```

---

## Task 9: gRPC Proto 扩展 + Go Server 改造

**Files:**
- Modify: `ai-service/proto/chat_service.proto`
- Regenerate: `ai-service/app/generated/` (Python)
- Regenerate: `server/rpc/` (Go)
- Modify: `ai-service/app/services/chat_service.py`
- Modify: `server/internal/logic/chat/chat_stream_logic.go`

- [ ] **Step 1: 更新 proto 文件**

在 `ai-service/proto/chat_service.proto` 中添加 `SkillInfo` 消息和 `ChatRequest.skills` 字段：

```protobuf
syntax = "proto3";
package aiservice;

option go_package = "ai-chat/rpc";

service ChatService {
  rpc ChatStream(ChatRequest) returns (stream ChatResponse);
}

message SkillInfo {
  string name = 1;
  string id = 2;
  string desc = 3;
}

message ChatRequest {
  string system_prompt = 1;
  repeated Message history = 2;
  string user_message = 3;
  string voice_type = 4;
  repeated SkillInfo skills = 5;
}

message Message {
  string role = 1;
  string content = 2;
}

message ChatResponse {
  oneof payload {
    string chunk = 1;
    string error = 2;
    bytes audio_chunk = 3;
    string sentence_text = 4;
  }
}
```

- [ ] **Step 2: 重新生成 Python gRPC 代码**

运行: `cd /Users/luxiao/project/ai-chat && make proto`

如果 Makefile 没有覆盖 Python 生成，手动运行：

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run python -m grpc_tools.protoc \
  -I proto \
  --python_out=app/generated \
  --grpc_python_out=app/generated \
  proto/chat_service.proto
```

- [ ] **Step 3: 重新生成 Go gRPC 代码**

运行: `cd /Users/luxiao/project/ai-chat && protoc --go_out=server --go-grpc_out=server proto/chat_service.proto`

或根据 Makefile 配置调整。生成的 `server/rpc/chat_service.pb.go` 应包含 `SkillInfo` 结构体和 `ChatRequest.Skills` 字段。

- [ ] **Step 4: 更新 chat_service.py 传递 skills**

修改 `ai-service/app/services/chat_service.py` 的 `ChatStream` 方法，将 `request.skills` 传给 `engine.chat_stream`：

将第 28-32 行：

```python
async for chunk in self._engine.chat_stream(
    system_prompt=request.system_prompt,
    history=history,
    user_message=request.user_message,
):
```

改为：

```python
skills = [{"name": s.name, "id": s.id, "desc": s.desc} for s in request.skills] if request.skills else None

async for chunk in self._engine.chat_stream(
    system_prompt=request.system_prompt,
    history=history,
    user_message=request.user_message,
    skills=skills,
):
```

- [ ] **Step 5: 更新 Go Server chat_stream_logic.go 传递 skills**

在 `server/internal/logic/chat/chat_stream_logic.go` 中，第 142 行构造 `ChatRequest` 时追加 skills。

在查询 character 之后（约第 95 行），解析 skills JSON：

```go
// 解析角色技能列表
var skillInfos []types.SkillInfo
if character.Skills.Valid && character.Skills.String != "" && character.Skills.String != "[]" {
    if err := json.Unmarshal([]byte(character.Skills.String), &skillInfos); err != nil {
        l.Errorf("failed to parse skills for character %d: %v", character.Id, err)
    }
}

// 构造 gRPC skills
var skillsProto []*rpc.SkillInfo
for _, s := range skillInfos {
    skillsProto = append(skillsProto, &rpc.SkillInfo{
        Name: s.Name,
        Id:   s.Id,
        Desc: s.Desc,
    })
}
```

然后在构造 `ChatRequest` 时追加 `Skills` 字段：

```go
stream, err := client.ChatStream(ctx, &rpc.ChatRequest{
    SystemPrompt: systemPrompt,
    History:      historyProto,
    UserMessage:  req.Content,
    VoiceType:    voiceType,
    Skills:       skillsProto,
})
```

- [ ] **Step 6: 验证 Go 编译通过**

运行: `cd /Users/luxiao/project/ai-chat/server && go build ./...`
预期: 编译成功

- [ ] **Step 7: 提交**

```bash
git add ai-service/proto/chat_service.proto ai-service/app/generated/ server/rpc/ ai-service/app/services/chat_service.py server/internal/logic/chat/chat_stream_logic.go
git commit -m "feat: extend gRPC proto with skills and pass from Go server to ai-service"
```

---

## Task 10: Tools 模块单元测试

**Files:**
- Create: `ai-service/tests/tools/__init__.py`
- Create: `ai-service/tests/tools/test_registry.py`
- Create: `ai-service/tests/tools/test_weather.py`
- Create: `ai-service/tests/tools/test_news.py`
- Create: `ai-service/tests/tools/test_city_adcode.py`

- [ ] **Step 1: 创建测试包**

```python
# ai-service/tests/tools/__init__.py
```

- [ ] **Step 2: test_city_adcode.py**

```python
from app.tools.city_adcode import resolve_adcode


def test_exact_match():
    assert resolve_adcode("北京市") == "110000"


def test_match_without_suffix():
    assert resolve_adcode("北京") == "110000"


def test_full_name_match():
    assert resolve_adcode("石家庄市") == "130100"


def test_unknown_city():
    assert resolve_adcode("不存在的城市") is None


def test_empty_string():
    assert resolve_adcode("") is None
```

- [ ] **Step 3: test_weather.py**

```python
from unittest.mock import AsyncMock, patch

import pytest

from app.tools.weather import query_weather


@pytest.mark.asyncio
async def test_weather_returns_formatted_text():
    """正常返回天气格式化文本"""
    mock_resp = AsyncMock()
    mock_resp.json.return_value = {
        "status": "1",
        "lives": [{
            "province": "北京",
            "city": "北京市",
            "weather": "晴",
            "temperature_float": "25.0",
            "winddirection": "东北",
            "windpower": "3",
            "humidity": "40",
            "reporttime": "2026-04-18 14:00:00",
        }],
    }
    mock_resp.raise_for_status = AsyncMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.weather.httpx.AsyncClient", return_value=mock_client):
        result = await query_weather("北京")

    assert "北京市" in result
    assert "晴" in result
    assert "25.0°C" in result


@pytest.mark.asyncio
async def test_weather_unknown_city():
    """未知城市返回提示"""
    result = await query_weather("火星")
    assert "未找到" in result
```

- [ ] **Step 4: test_news.py**

```python
from unittest.mock import AsyncMock, patch

import pytest

from app.tools.news import query_news


@pytest.mark.asyncio
async def test_news_returns_top5():
    """正常返回 Top 5 格式化文本"""
    mock_resp = AsyncMock()
    mock_resp.json.return_value = {
        "code": 200,
        "data": [
            {"title": "新闻一"},
            {"title": "新闻二"},
            {"title": "新闻三"},
            {"title": "新闻四"},
            {"title": "新闻五"},
        ],
    }
    mock_resp.raise_for_status = AsyncMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.news.httpx.AsyncClient", return_value=mock_client):
        result = await query_news()

    assert "1. 新闻一" in result
    assert "5. 新闻五" in result
    assert len(result.split("\n")) == 5


@pytest.mark.asyncio
async def test_news_api_failure():
    """API 失败返回提示"""
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=Exception("timeout"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.news.httpx.AsyncClient", return_value=mock_client):
        result = await query_news()

    assert "不可用" in result
```

- [ ] **Step 5: test_registry.py**

```python
from app.tools.registry import execute_tool, get_tools_definitions


def test_get_tools_definitions_filters_by_skill_ids():
    defs = get_tools_definitions(["weather"])
    assert len(defs) == 1
    assert defs[0]["function"]["name"] == "weather"


def test_get_tools_definitions_empty_list():
    assert get_tools_definitions([]) == []


def test_get_tools_definitions_unknown_id():
    assert get_tools_definitions(["unknown"]) == []


def test_get_tools_definitions_all():
    defs = get_tools_definitions(["weather", "news"])
    assert len(defs) == 2
```

- [ ] **Step 6: 运行全部测试**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run pytest tests/ -v`
预期: 全部通过

- [ ] **Step 7: 提交**

```bash
git add ai-service/tests/tools/
git commit -m "test(ai-service): add unit tests for tools module"
```

---

## Task 11: 端到端验证 + 更新 CLAUDE.md

**Files:**
- Modify: `CLAUDE.md` (更新进展)
- Modify: `ai-service/CLAUDE.md` (更新模块状态)

- [ ] **Step 1: 启动基础设施**

运行: `cd /Users/luxiao/project/ai-chat && make infra`

- [ ] **Step 2: 启动 ai-service**

运行: `cd /Users/luxiao/project/ai-chat/ai-service && uv run python -m app.main`

- [ ] **Step 3: 启动 Go Server**

运行: `cd /Users/luxiao/project/ai-chat/server && go run aichat.go -f etc/aichat.yaml`

- [ ] **Step 4: 测试诸葛亮角色对话（天气技能）**

用 curl 或前端与诸葛亮对话，发送"今天北京天气怎么样"，验证回复中包含天气信息且以角色语气输出。

- [ ] **Step 5: 测试诸葛亮角色对话（新闻技能）**

发送"最近有什么新闻"，验证回复包含热搜内容。

- [ ] **Step 6: 测试普通角色对话不触发工具**

与李白对话发送"今天天气怎么样"，验证不触发工具调用，正常对话。

- [ ] **Step 7: 更新 CLAUDE.md 进展**

在根 `CLAUDE.md` 的"当前进展"中标记 Phase 5.1 为已完成。在 `ai-service/CLAUDE.md` 中标记 mcp 模块为已完成。

- [ ] **Step 8: 提交**

```bash
git add CLAUDE.md ai-service/CLAUDE.md
git commit -m "docs: update CLAUDE.md to reflect Phase 5.1 completion"
```

---

## 自审检查

- **Spec 覆盖率：** 所有 11 个设计章节均对应 Task 1-11
- **占位符扫描：** 无 TBD/TODO/“稍后实现” — Task 2 中 city_adcode 数据标记为"...完整 337 条数据..."，实现时从 `/Users/luxiao/Downloads/AMap_adcode_citycode.xlsx` 生成
- **类型一致性：** `StreamEvent = TextChunk | ToolCallInfo` 在 client.py 定义，在 dialogue_engine.py 和测试中一致使用；`execute_tool(name, arguments)` 签名在 registry.py 定义，在 dialogue_engine.py 中一致调用
