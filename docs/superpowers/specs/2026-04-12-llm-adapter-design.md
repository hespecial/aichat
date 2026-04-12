# Phase 3.2 - AI Service LLM 适配层设计

**日期:** 2026-04-12
**状态:** 设计定稿

---

## 概述

Phase 3.2 为 ai-service 实现 LLM 适配层（`app/llm/`），封装七牛云 AI 推理 API（OpenAI SDK 兼容），提供流式和非流式对话能力。本模块不涉及 gRPC 服务暴露和 prompt 模板拼装，仅作为独立的 LLM 调用适配层。

## 设计决策

| 决策项 | 选择 | 理由 |
|--------|------|------|
| LLM Provider | 七牛云 AI 推理 API | 兼容 OpenAI SDK，国内直连 |
| 模型 | doubao-seed-2.0-pro | 用户选定 |
| 架构模式 | 精简适配器（单 Client 类） | 单 provider，YAGNI |
| 配置管理 | pydantic-settings + .env | 已有依赖，统一方案 |
| 上下文管理 | 固定窗口截断（最近 20 条） | 简单可靠 |
| 流式支持 | OpenAI SDK stream=True | 前端打字机效果需要 |

## 文件结构

```
ai-service/
├── app/
│   ├── __init__.py         # 已有
│   ├── main.py             # 改造：加载配置 + 交互式测试入口
│   └── llm/                # 新增
│       ├── __init__.py     # 导出 LLMClient, LLMConfig
│       ├── config.py       # LLMConfig 配置类
│       └── client.py       # LLMClient 核心类
├── .env.example            # 新增：配置模板
└── pyproject.toml          # 无需改动（已有 openai, pydantic-settings）
```

## 配置设计（config.py）

```python
from pydantic_settings import BaseSettings

class LLMConfig(BaseSettings):
    base_url: str = "https://api.qnaigc.com/v1"
    api_key: str                # 必填，从 LLM_API_KEY 环境变量读取
    model: str = "doubao-seed-2.0-pro"
    max_tokens: int = 2048
    temperature: float = 0.7
    max_history: int = 20       # 保留最近 20 条对话历史

    model_config = SettingsConfigDict(env_prefix="LLM_")
```

环境变量前缀 `LLM_`，通过 `.env` 文件加载。

## 核心接口（client.py）

### LLMClient 类

```python
class LLMClient:
    def __init__(self, config: LLMConfig)
```

### chat_stream — 流式对话

```python
async def chat_stream(
    self,
    system_prompt: str,
    messages: list[dict],   # [{"role": "user"/"assistant", "content": "..."}]
    user_message: str,
) -> AsyncIterator[str]
```

- 组装消息：`[{"role": "system", "content": system_prompt}] + messages[-max_history:] + [{"role": "user", "content": user_message}]`
- 调用 `openai.ChatCompletion.create(stream=True)`
- 逐 chunk yield `delta.content`（跳过 None）

### chat — 非流式对话

```python
async def chat(
    self,
    system_prompt: str,
    messages: list[dict],
    user_message: str,
) -> str
```

- 消息组装逻辑同上
- 调用 `openai.ChatCompletion.create(stream=False)`
- 返回完整 content 字符串

### 错误处理

- 捕获 `openai.APIError` 及子类（`AuthenticationError`、`RateLimitError`、`APITimeoutError`）
- 转为自定义 `LLMError`，包含 `retryable: bool` 标记
- `RateLimitError`、`APITimeoutError` → `retryable=True`
- 其他错误 → `retryable=False`

## 启动入口改造（main.py）

- 加载 `.env`，初始化 `LLMConfig` 和 `LLMClient`
- 提供交互式命令行测试：输入消息 → 打印流式回复
- 用于独立验证 LLM 调用是否正常

```bash
cd ai-service
cp .env.example .env   # 填入真实 API Key
uv run python -m app.main
```

## 配置模板（.env.example）

```
LLM_API_KEY=your-qiniu-api-key
LLM_BASE_URL=https://api.qnaigc.com/v1
LLM_MODEL=doubao-seed-2.0-pro
```

## 不包含的内容

| 内容 | 归属阶段 |
|------|----------|
| prompt 模板拼装（角色人设 + 对话策略） | Phase 3.3 `app/core/prompt_builder.py` |
| 对话编排引擎 | Phase 3.3 `app/core/dialogue_engine.py` |
| gRPC 服务定义与暴露 | Phase 3.3/3.4 |
| tool/skill calling（观星、八卦等） | Phase 5 `app/mcp/` |

## 验证标准

1. `chat()` 能返回完整的角色回复文本
2. `chat_stream()` 能逐 chunk 输出，模拟打字机效果
3. 使用 characters 表中的 system_prompt 能触发角色扮演行为
4. 历史消息超过 max_history 时自动截断旧消息
5. API Key 错误、网络超时等异常能正确捕获和报告
