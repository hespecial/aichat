# Phase 3.3 - AI 服务对话编排引擎设计

> 模块：`ai-service/app/core/`
> 范围：仅 Python 核心层（prompt_builder + dialogue_engine），不含 gRPC

## 1. 目标

在 LLMClient（Phase 3.2）之上构建对话编排层，负责：
1. 拼装发给 LLM 的完整消息列表（prompt_builder）
2. 编排调用 LLMClient 实现流式对话（dialogue_engine）

## 2. 模块结构

```
ai-service/app/
├── llm/                     # 已有（Phase 3.2）
│   ├── config.py
│   ├── client.py            # 接口变更：chat(messages) / chat_stream(messages)
│   └── __init__.py
├── core/                    # 新增
│   ├── __init__.py
│   ├── prompt_builder.py    # prompt 拼装（纯函数）
│   └── dialogue_engine.py   # 对话编排（类）
├── main.py                  # 不改动
└── __init__.py
```

## 3. PromptBuilder

**文件：** `app/core/prompt_builder.py`

纯函数，无状态：

```python
def build_messages(
    system_prompt: str,
    history: list[dict],       # [{"role": "user/assistant", "content": "..."}]
    user_message: str,
    max_history: int = 20,
) -> list[dict]:
    """拼装发给 LLM 的完整消息列表"""
```

**逻辑：**
1. 截断 history 保留最近 `max_history` 条
2. 组装：`[{"role": "system", "content": system_prompt}] + 截断后的 history + [{"role": "user", "content": user_message}]`
3. 返回完整 messages 列表

**扩展预留：** Phase 5 加技能系统时，在此函数中追加技能提示片段，不影响 DialogueEngine。

## 4. LLMClient 接口变更

将消息拼装职责从 LLMClient 移到 PromptBuilder，LLMClient 退化为纯 LLM 调用层。

**变更前（Phase 3.2）：**
```python
async def chat(self, system_prompt: str, messages: list[dict], user_message: str) -> str
async def chat_stream(self, system_prompt: str, messages: list[dict], user_message: str) -> AsyncIterator[str]
```

**变更后：**
```python
async def chat(self, messages: list[dict]) -> str
async def chat_stream(self, messages: list[dict]) -> AsyncIterator[str]
```

**同步清理：**
- 删除 `LLMClient._build_messages` 私有方法（职责已迁移到 PromptBuilder）
- `LLMConfig.max_history` 字段移除（截断逻辑由 PromptBuilder 管理）
- `app/main.py` 交互式测试入口适配新签名

## 5. DialogueEngine

**文件：** `app/core/dialogue_engine.py`

```python
class DialogueEngine:
    def __init__(self, llm_client: LLMClient):
        self._llm = llm_client

    async def chat_stream(
        self,
        system_prompt: str,
        history: list[dict],
        user_message: str,
    ) -> AsyncIterator[str]:
        """流式对话，yield 文本片段"""
```

**逻辑：**
1. 调用 `build_messages()` 拼装消息列表
2. 将拼装结果传给 `self._llm.chat_stream(messages)`
3. 流式 yield 每个 chunk

**错误处理：** 透传 `LLMError`，不做额外包装。重试和错误响应策略由调用方（未来 gRPC 服务层）决定。

**仅提供流式接口：** 实际对话场景只需要流式输出。非流式需求可通过收集流式结果实现，不单独提供 `chat()` 方法。

## 6. 调用关系

```
调用方（未来 gRPC 服务）
  │
  ▼
DialogueEngine.chat_stream(system_prompt, history, user_message)
  │
  ├─► build_messages(system_prompt, history, user_message) → messages
  │
  └─► LLMClient.chat_stream(messages) → AsyncIterator[str]
        │
        └─► OpenAI SDK → 七牛云 API
```

## 7. 测试策略

### prompt_builder 测试（`tests/core/test_prompt_builder.py`）
- 纯函数测试，不需要 mock
- 验证：消息列表顺序正确、history 截断生效、system/user 消息角色正确

### dialogue_engine 测试（`tests/core/test_dialogue_engine.py`）
- Mock LLMClient，验证 build_messages 输出正确传入 chat_stream
- 不做真实 LLM 调用

### LLMClient 回归测试
- 现有 `tests/llm/test_client.py` 适配新签名 `chat(messages)` / `chat_stream(messages)`
- 保证已有测试通过

## 8. 不包含

- gRPC proto 定义和服务暴露（后续 Phase）
- server 端 gRPC client 对接（Phase 3.4）
- 技能/工具调用集成（Phase 5）
- 非流式对话接口
- 交互式测试入口改动
