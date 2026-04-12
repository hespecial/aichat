# Phase 3.4 — SSE 流式对话完整链路设计

> 日期：2026-04-12
> 状态：待实现
> 前置：Phase 3.1（会话模块）、Phase 3.2（LLM 适配层）、Phase 3.3（对话编排引擎）

## 概述

打通从浏览器到 LLM 的完整流式对话链路：

```
浏览器 POST → Go Server → gRPC → Python AI Service → DialogueEngine → LLM → 流式 SSE 返回
```

**核心决策：**
- 客户端 ↔ 服务端：**SSE**（基于 HTTP POST 的流式响应），非 WebSocket
- 服务端 ↔ AI 服务：**gRPC 服务端流式**
- 消息格式：JSON
- JWT 鉴权：复用现有 REST 中间件（标准 HTTP Header）

## 1. gRPC Proto 定义

文件：`ai-service/proto/chat_service.proto`

```protobuf
syntax = "proto3";
package aiservice;

service ChatService {
  rpc ChatStream(ChatRequest) returns (stream ChatResponse);
}

message ChatRequest {
  string system_prompt = 1;
  repeated Message history = 2;
  string user_message = 3;
}

message Message {
  string role = 1;      // "user" | "assistant"
  string content = 2;
}

message ChatResponse {
  oneof payload {
    string chunk = 1;   // 流式文本片段
    string error = 2;   // 错误信息
  }
}
```

**设计要点：**
- `ChatStream` 是服务端流式 RPC，一次请求，流式返回多个 `ChatResponse`
- `history` 传结构化消息列表，与 `prompt_builder.build_messages` 输入对齐
- `ChatResponse` 用 `oneof` 区分正常 chunk 和错误
- gRPC 层只负责 AI 推理，不涉及 DB 操作

**Proto 生成：**
- Go 输出：`server/rpc/`
- Python 输出：`ai-service/app/generated/`
- 通过 `make proto` 或 `scripts/proto-gen.sh` 生成

## 2. Python gRPC 服务端

### 新增文件

```
ai-service/app/
├── generated/              # protoc 生成的 Python gRPC 代码（__init__.py + *_pb2.py + *_grpc.py）
├── services/
│   ├── __init__.py
│   └── chat_service.py     # gRPC ChatService 实现
├── core/                   # 已有：dialogue_engine.py, prompt_builder.py
├── llm/                    # 已有：client.py
└── main.py                 # 改造：启动 gRPC 服务器
```

### chat_service.py

- 注入 `DialogueEngine` 实例
- `ChatStream` 方法：解析 request → 调用 `dialogue_engine.chat_stream()` → 逐 chunk yield `ChatResponse(chunk=chunk)`
- 异常兜底：捕获 `LLMError` 后 yield `ChatResponse(error=str(e))` 并 return
- 不涉及任何 DB 操作

### main.py 改造

- 启动 gRPC 服务器，监听 `0.0.0.0:50051`（从环境变量读取端口）
- 初始化链：`LLMConfig` → `LLMClient` → `DialogueEngine` → 注册 `ChatService`
- 保留交互式 CLI 测试入口（`--test` 参数）

### 消息流

```
gRPC ChatRequest → 解析 system_prompt, history, user_message
  → dialogue_engine.chat_stream(system_prompt, history, user_message)
  → for each chunk: yield ChatResponse(chunk=chunk)
  → 正常结束
  → 异常: yield ChatResponse(error=str) + return
```

## 3. Go 端 SSE Handler + gRPC Client

### 新增/修改文件

```
server/
├── internal/
│   ├── config/config.go           # 扩展 AiService 配置
│   ├── svc/service_context.go     # 添加 gRPC 连接
│   ├── handler/
│   │   ├── routes.go              # 添加 SSE 路由
│   │   └── chat/
│   │       └── chatstreamhandler.go  # SSE handler
│   ├── logic/
│   │   └── chat/
│   │       └── chatstreamlogic.go    # 编排逻辑
│   └── types/types.go             # 添加请求/响应类型
├── rpc/                           # protoc 生成的 Go gRPC 代码
└── go.mod                         # 无需新增依赖（grpc 已在间接依赖中）
```

### API 设计

```
POST /api/v1/conversations/:id/chat
Authorization: Bearer <JWT>
Content-Type: application/json

Request Body:
{ "content": "你好" }

Response (成功):
Content-Type: text/event-stream

data: {"type":"chunk","content":"你"}
data: {"type":"chunk","content":"好"}
data: {"type":"done","messageId":456}

Response (AI 服务错误):
Content-Type: text/event-stream

data: {"type":"error","code":5002,"message":"AI 服务响应异常"}
```

### 数据流（完整 11 步）

```
POST /api/v1/conversations/:id/chat
  │
  ├─ 1. JWT 鉴权（复用现有中间件）
  ├─ 2. 校验会话归属（userId 匹配）
  ├─ 3. 查 character 获取 system_prompt
  ├─ 4. 查最近 N 条消息作为 history
  ├─ 5. INSERT 用户消息到 messages 表
  │
  ├─ 6. 设置 SSE Header（Content-Type: text/event-stream）
  ├─ 7. gRPC 调用 ChatStream(system_prompt, history, user_message)
  │
  ├─ 8. 逐 chunk 写 SSE event：
  │     data: {"type":"chunk","content":"..."}
  │
  ├─ 9. gRPC 流结束，收集完整回复文本
  ├─ 10. INSERT 助手消息到 messages 表
  └─ 11. 写 SSE 结束 event：
        data: {"type":"done","messageId":456}
```

### SSE Handler 实现要点

- 直接操作 `http.ResponseWriter`，使用 `http.Flusher` 推送
- 请求体：`{ "content": "你好" }`，从 URL path 获取 `conversationId`
- SSE event 格式：`data: {JSON}\n\n`
- **关键顺序**：先校验参数 + 鉴权 + 查数据，确认无误后再写 SSE Header（一旦写了 200 状态码就不能改）

### gRPC Client 封装

- `ServiceContext` 添加 `grpcConn *grpc.ClientConn` 字段
- 服务启动时建立连接（`grpc.Dial`），服务关闭时断开
- 通过生成的 gRPC stub 调用 `ChatStream`

### Config 扩展

```go
AiService struct {
    Host    string
    Timeout int64  // gRPC 调用超时（秒），默认 60
}
```

## 4. 错误处理

### 分层策略

| 层级 | 错误场景 | 处理方式 |
|------|----------|----------|
| Handler | JWT 无效、会话不存在、无权访问 | 返回标准 JSON 错误（SSE 还没开始） |
| Handler | gRPC 连接失败 | SSE 写 `{"type":"error","code":5001}` |
| gRPC Client | gRPC 调用超时/网络错误 | 透传给 handler |
| Python gRPC 服务 | LLM 调用失败 | yield `ChatResponse(error=...)` 后结束 |
| Handler | 收到 gRPC error chunk | SSE 写 `{"type":"error","code":5002}` |

**核心规则：** SSE Header 一旦写出（HTTP 200），后续错误只能通过 SSE event 传递。

### 新增错误码

| 错误码 | 常量 | 消息 |
|--------|------|------|
| 5001 | `CodeAIServiceUnavailable` | AI 服务暂时不可用 |
| 5002 | `CodeAIServiceError` | AI 服务响应异常 |

## 5. 测试策略

| 测试对象 | 方式 | 范围 |
|----------|------|------|
| Python gRPC 服务 | pytest + mock LLMClient | ChatStream 正常流、错误流、空历史 |
| Go SSE handler | curl 测试脚本 | 端到端流式输出、错误场景 |
| gRPC proto | protoc 编译验证 | Go + Python 代码生成无报错 |

**不做 Go 单元测试**——handler 依赖 gRPC 连接和数据库，curl 脚本验证更实际（毕设项目，务实优先）。

## 6. 不在范围内

以下内容明确不在 Phase 3.4 范围内：

- 前端聊天 UI（Phase 3.5）
- 语音交互（Phase 4）
- 技能系统/MCP（Phase 5）
- WebSocket（已决定使用 SSE 替代）
- 多轮并发控制（同一会话同时只允许一个流式请求，暂不实现锁机制）
