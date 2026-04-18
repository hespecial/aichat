# Phase 5.1 - AI 服务工具技能系统设计

> 日期：2026-04-18
> 范围：ai-service 内部工具技能系统，实现天气查询和新闻查询两个技能

## 1. 概述

### 目标

让拥有技能的角色（如诸葛亮）在对话中自动调用外部工具（天气查询、新闻查询），将结果以角色语气融入回复。

### 核心机制

采用 LLM Function Calling（OpenAI-compatible tools 参数）：
- LLM 自主判断是否需要调用工具，普通对话不触发
- 工具调用是 LLM 内部循环，前端无感知
- 需要技能时多一次 LLM 请求（第1次返回工具调用指令，执行工具后第2次生成最终回复）

### 技能范围

| 技能 ID | 显示名 | 数据源 | 说明 |
|---------|--------|--------|------|
| weather | 观星 | 高德天气 API | 查询指定城市实时天气，城市参数动态传入 |
| news | 八卦 | 百度热搜 API | 获取当前 Top 5 热搜，无需参数 |

## 2. 数据流

```
用户消息 → Go Server → gRPC(含 skills) → ai-service
                                              ↓
                                    Prompt Builder(追加技能提示)
                                              ↓
                                    LLM Chat Stream(带 tools 参数)
                                              ↓
                                    收到 tool_call?
                                      ├── 否 → 直接输出文本 chunk
                                      └── 是 → 调用工具函数 → 结果回传 LLM → 继续流式输出
                                              ↓
                                    gRPC 流返回 → SSE → 前端
```

## 3. 新增模块：app/tools/

```
ai-service/app/tools/
├── __init__.py
├── config.py          # 工具 API 配置（pydantic-settings, TOOLS_ 前缀）
├── registry.py        # 工具注册表：OpenAI tools 定义 + 调用分发
├── weather.py         # 天气工具（高德 API + 城市名→adcode 映射）
├── news.py            # 新闻工具（百度热搜 API）
└── city_adcode.py     # 市级城市名→adcode 映射表（约333个地级市）
```

### 3.1 config.py

```python
class ToolsConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TOOLS_")

    weather_api_url: str = "https://restapi.amap.com/v3/weather/weatherInfo"
    weather_api_key: str = ""  # 高德 API Key
    news_api_url: str = "https://v2.xxapi.cn/api/baiduhot"
```

配置写入 `ai-service/.env`：

```
TOOLS_WEATHER_API_KEY=xxx
```

### 3.2 registry.py

每个工具注册两部分：**tool definition**（OpenAI tools 格式）和 **executor**（异步函数）。

接口：
- `get_tools_definitions(skill_ids: list[str]) -> list[dict]` — 根据角色技能列表返回对应的 tools 定义
- `async execute_tool(name: str, arguments: dict) -> str` — 执行工具调用，返回结果字符串

tools 定义示例：

```json
{
    "type": "function",
    "function": {
        "name": "weather",
        "description": "查询指定城市的实时天气信息",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "城市名称，如北京、上海、成都"
                }
            },
            "required": ["city"]
        }
    }
}
```

```json
{
    "type": "function",
    "function": {
        "name": "news",
        "description": "获取当前的热门新闻榜单",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
}
```

### 3.3 weather.py

- 调用高德天气 API（`restapi.amap.com/v3/weather/weatherInfo?key=xxx&city=adcode`）
- 城市名通过 `city_adcode.py` 映射表转为 adcode
- 映射表覆盖约 333 个地级市，来源于高德行政区划编码表
- 支持简称匹配：用户说"北京"可匹配"北京市"
- 返回格式化文本：`"北京市，晴，25°C，东北风 3级，湿度 40%，数据更新时间 2026-04-18 14:00"`
- 城市名无法匹配时返回错误提示

### 3.4 news.py

- 调用百度热搜 API（`v2.xxapi.cn/api/baiduhot`），GET 请求，无需参数
- 解析响应，返回 Top 5 热搜标题
- 返回格式化文本：`"1. 标题一\n2. 标题二\n3. 标题三\n4. 标题四\n5. 标题五"`

### 3.5 city_adcode.py

一个 Python 字典，映射城市名到 adcode：

```python
CITY_ADCODE = {
    "北京市": "110000",
    "上海": "310000",
    "石家庄市": "130100",
    ...
}
```

匹配策略：
1. 精确匹配（如"北京市"）
2. 去掉"市"字后匹配（如"北京"→"北京市"）
3. 都不匹配则返回 None

## 4. LLM Client 改造

### 文件：`ai-service/app/llm/client.py`

`chat_stream` 方法扩展：

```python
# 改造前
async def chat_stream(self, messages: list[dict]) -> AsyncIterator[str]

# 改造后
async def chat_stream(
    self,
    messages: list[dict],
    tools: list[dict] | None = None
) -> AsyncIterator[StreamEvent]
```

新增 `StreamEvent` 类型：

```python
from dataclasses import dataclass

@dataclass
class TextChunk:
    content: str

@dataclass
class ToolCallInfo:
    id: str
    name: str
    arguments: str  # JSON 字符串

StreamEvent = TextChunk | ToolCallInfo
```

**关键实现：**
- `tools` 参数透传给 OpenAI API 的 `tools` 字段
- 流式遍历 delta 时，除了处理 `delta.content`（文本），还要处理 `delta.tool_calls`（工具调用）
- tool_calls 的参数是分片到达的，需要累积拼接完整 JSON
- 一个流中可能包含多个 tool_call，都收集完后 yield

## 5. Prompt Builder 改造

### 文件：`ai-service/app/core/prompt_builder.py`

`build_messages` 签名扩展：

```python
def build_messages(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_history: int = 20,
    skills: list[dict] | None = None  # 新增
) -> list[dict]:
```

当 `skills` 非空时，在 system_prompt 末尾追加技能提示：

```
{原始 system_prompt}

你拥有以下技能，可以在对话中使用：
- 观星：可以查询指定城市的实时天气信息。当用户询问天气相关问题时，使用此技能。
- 八卦：可以获取当前的热门新闻。当用户询问热点/新闻相关问题时，使用此技能。
使用技能时，请用角色语气自然地将结果融入对话中，不要提及"工具"或"API"。
```

技能描述文本由 `registry.py` 中的工具定义的 `description` 字段生成。

## 6. Dialogue Engine 改造

### 文件：`ai-service/app/core/dialogue_engine.py`

`chat_stream` 签名扩展：

```python
async def chat_stream(
    self,
    system_prompt: str,
    history: list[dict],
    user_message: str,
    skills: list[dict] | None = None  # 新增
) -> AsyncIterator[str]
```

**改造后流程：**

```
1. 从 skills 生成 tools 定义（registry.get_tools_definitions）
2. build_messages(system_prompt, history, user_message, skills=skills)
3. chat_stream(messages, tools=tools)
4. 遍历 StreamEvent:
   - TextChunk → yield content（和之前一样）
   - ToolCallInfo → 收集所有 tool_calls
5. 如果有 tool_calls:
   a. 逐个执行：execute_tool(name, arguments)
   b. 将 tool_call 和结果拼入 messages（OpenAI 标准格式）
   c. 再次 chat_stream(messages, tools=None) → yield 文本
```

**要点：**
- 第二次 LLM 请求不带 tools 参数，确保直接生成文本
- 工具执行失败时，将错误信息作为工具结果回传，LLM 会自然告知用户
- 对上游（gRPC servicer）的接口不变，仍然 yield str

## 7. gRPC Proto 扩展

### 文件：`ai-service/proto/chat_service.proto`

```protobuf
message SkillInfo {
  string name = 1;  // 技能显示名（如"观星"）
  string id = 2;    // 技能标识（如"weather"）
  string desc = 3;  // 技能描述（如"预测天气"）
}

message ChatRequest {
  string system_prompt = 1;
  repeated Message history = 2;
  string user_message = 3;
  string voice_type = 4;
  repeated SkillInfo skills = 5;  // 新增：角色技能列表
}
```

ChatResponse 不变 — 工具调用是内部循环，SSE 事件类型不变。

## 8. Go Server 改造

### 文件：`server/internal/logic/chat/chat_stream_logic.go`

改动集中在构造 gRPC 请求时：

1. 从 character 记录中解析 skills JSON 字段为 `[]SkillInfo`（已有 JSON 解析逻辑）
2. 构造 `ChatRequest` 时追加 `Skills` 字段
3. SSE 逻辑不变

## 9. 错误处理

| 场景 | 处理方式 |
|------|---------|
| 天气 API 超时/失败 | 将错误信息回传 LLM："天气查询暂时不可用" |
| 新闻 API 超时/失败 | 将错误信息回传 LLM："新闻查询暂时不可用" |
| 城市名无法匹配 adcode | 回传 LLM："未找到该城市"，LLM 会提示用户换一个城市名 |
| LLM 返回未知工具名 | 忽略，不调用，当作普通文本输出 |
| 工具参数解析失败 | 回传 LLM："参数格式有误"，让 LLM 自行修正 |

**原则：工具调用失败不中断对话，始终让 LLM 有机会生成回复。**

## 10. 测试策略

| 测试类型 | 目标模块 | 内容 |
|---------|---------|------|
| 单元测试 | `tools/registry.py` | 工具注册、按 skill_ids 过滤定义 |
| 单元测试 | `tools/weather.py` | 城市名→adcode 映射、API 响应解析 |
| 单元测试 | `tools/news.py` | API 响应解析 |
| 单元测试 | `core/prompt_builder.py` | skills 提示拼接 |
| 单元测试 | `llm/client.py` | StreamEvent 解析、tool_call 累积 |
| 集成测试 | `core/dialogue_engine.py` | 带 skills 的完整流式调用（mock API + mock LLM） |

所有测试 mock 外部 API 调用，不对真实 API 发请求。

## 11. 改动文件清单

| 操作 | 文件 | 说明 |
|------|------|------|
| 新增 | `ai-service/app/tools/__init__.py` | 模块初始化 |
| 新增 | `ai-service/app/tools/config.py` | 工具 API 配置 |
| 新增 | `ai-service/app/tools/registry.py` | 工具注册表 |
| 新增 | `ai-service/app/tools/weather.py` | 天气工具 |
| 新增 | `ai-service/app/tools/news.py` | 新闻工具 |
| 新增 | `ai-service/app/tools/city_adcode.py` | 城市名→adcode 映射 |
| 改造 | `ai-service/app/llm/client.py` | 支持 tools 参数 + StreamEvent |
| 改造 | `ai-service/app/core/prompt_builder.py` | 追加技能提示 |
| 改造 | `ai-service/app/core/dialogue_engine.py` | 工具调用循环 |
| 改造 | `ai-service/app/services/chat_service.py` | 传递 skills 给 dialogue engine |
| 改造 | `ai-service/proto/chat_service.proto` | 新增 SkillInfo + ChatRequest.skills |
| 改造 | `server/internal/logic/chat/chat_stream_logic.go` | 传递 skills 给 gRPC |
| 新增 | `ai-service/app/tests/test_tools.py` | 工具模块单元测试 |
| 修改 | `ai-service/.env` | 添加 TOOLS_ 配置 |
