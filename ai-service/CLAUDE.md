# AI Service 子工程指南

> 本文件为 Claude Code 提供 AI 服务子工程的上下文。

## 技术栈

| 技术 | 版本 | 说明 |
|------|------|------|
| Python | 3.11+ | 编程语言 |
| uv | latest | 包管理器 |
| gRPC | 1.60+ | RPC 框架 |
| OpenAI | 1.10+ | LLM SDK |
| websockets | 12.0+ | TTS WSS 客户端 |
| MCP | 0.9+ | 技能协议 |

## 目录结构

```
ai-service/
├── app/
│   ├── services/            # gRPC 服务实现
│   │   └── chat_service.py  # ChatServiceServicer（包装 DialogueEngine）
│   ├── generated/           # protoc 生成的 Python gRPC 代码
│   │   ├── chat_service_pb2.py
│   │   └── chat_service_pb2_grpc.py
│   ├── core/                # 核心引擎
│   │   ├── dialogue_engine.py
│   │   └── prompt_builder.py
│   ├── tools/                # 工具技能系统
│   │   ├── __init__.py      # 模块初始化
│   │   ├── config.py        # ToolsConfig（pydantic-settings, TOOLS_ 前缀）
│   │   ├── registry.py      # 工具注册表（OpenAI tools 定义 + 调用分发）
│   │   ├── weather.py       # 天气工具（高德天气 API）
│   │   ├── news.py          # 新闻工具（百度热搜 API）
│   │   ├── deduction.py     # 推演工具（查询用户上一个交谈角色，实现跨角色联动）
│   │   └── city_adcode.py   # 城市名→adcode 映射表（337 个市级城市）
│   ├── tts/                 # TTS 适配层
│   │   ├── __init__.py      # 导出 TTSClient, TTSConfig, TTSError, SentenceSplitter
│   │   ├── config.py        # TTSConfig（pydantic-settings, TTS_ 前缀）
│   │   ├── client.py        # TTSClient（七牛云 WSS TTS）+ TTSError
│   │   └── splitter.py      # SentenceSplitter（句级切分：。！？…；\n）
│   ├── stt/                 # STT 适配层
│   ├── llm/                 # LLM 适配层
│   │   ├── client.py        # LLMClient（chat + chat_stream）
│   │   └── config.py        # LLMConfig（pydantic-settings）
│   ├── main.py              # 入口（gRPC 服务器 / --test 交互式测试）
│   └── utils/               # 工具函数
├── proto/                   # Proto 定义
│   └── chat_service.proto   # ChatStream RPC 定义
├── tests/                   # 测试
│   ├── core/                # dialogue_engine + prompt_builder 测试
│   ├── tts/                 # TTS 模块测试（config + splitter + client）
│   ├── llm/                 # LLM 模块测试
│   ├── tools/               # 工具模块测试（city_adcode + weather + news + registry）
│   └── services/            # chat_service 测试（含 TTS 集成测试）
├── .env                     # LLM API 配置（七牛云）
└── pyproject.toml           # 依赖声明
```

## 编码规范

### 命名约定

| 类型 | 规范 | 示例 |
|------|------|------|
| 模块/包 | 小写+下划线 | `dialogue_engine.py` |
| 类 | PascalCase | `DialogueEngine` |
| 函数/变量 | snake_case | `process_stream` |
| 常量 | UPPER_SNAKE_CASE | `MAX_CONTEXT_LENGTH` |

### 代码风格

- 遵循 PEP 8
- 使用类型注解
- 使用 async/await 处理异步

```python
async def process_message(
    self,
    conversation_id: str,
    content: str
) -> AsyncIterator[ChatResponse]:
    """处理消息并返回流式响应"""
    pass
```

## 当前模块进展

| 模块 | 状态 | 说明 |
|------|------|------|
| llm | ✅ 完成 | LLM 适配层（七牛云 doubao-seed-2.0-pro） |
| dialogue | ✅ 完成 | 对话编排引擎（prompt_builder + dialogue_engine） |
| gRPC 服务 | ✅ 完成 | ChatServiceServicer（端口 50051，默认启动） |
| tts | ✅ 完成 | TTS 适配层（七牛云 WSS TTS，句级流式，MP3 输出） |
| stt | ➖ 不做 | 已裁剪（仅做 TTS 语音播报） |
| mcp | ✅ 完成 | 工具技能系统（天气+新闻+推演，LLM Function Calling） |

## 依赖管理

使用 `uv` 进行依赖管理：

```bash
uv sync              # 安装依赖
uv add <package>     # 添加依赖
uv remove <package>  # 移除依赖
uv run <command>     # 运行命令
```

## 常用命令

```bash
uv run python -m app.main                # 启动 gRPC 服务（默认端口 50051）
uv run python -m app.main --port 50052   # 指定端口
uv run python -m app.main --test         # 交互式命令行测试
uv run pytest                            # 运行全部测试
uv run pytest tests/services/ -v         # 仅运行 gRPC 服务测试
uv run ruff check app/                   # 代码检查
```
