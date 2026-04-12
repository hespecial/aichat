# SSE 流式对话完整链路 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 打通从浏览器到 LLM 的完整流式对话链路（POST SSE + gRPC）

**Architecture:** 客户端通过 POST 请求发送消息，服务端以 SSE 流式返回 AI 回复。Go server 通过 gRPC 调用 Python AI 服务，AI 服务包装 DialogueEngine 暴露流式 RPC。

**Tech Stack:** gRPC (protobuf + grpcio + grpc-go), SSE (HTTP POST + text/event-stream), Go-Zero REST

**设计文档:** `docs/superpowers/specs/2026-04-12-sse-chat-streaming-design.md`

---

## File Structure

### 新建文件

| 文件 | 职责 |
|------|------|
| `ai-service/proto/chat_service.proto` | gRPC 服务定义 |
| `ai-service/app/generated/__init__.py` | 生成代码包标记 |
| `ai-service/app/generated/chat_service_pb2.py` | protoc 生成 |
| `ai-service/app/generated/chat_service_pb2_grpc.py` | protoc 生成 |
| `ai-service/app/services/__init__.py` | 服务层包标记 |
| `ai-service/app/services/chat_service.py` | gRPC 服务实现 |
| `ai-service/tests/services/__init__.py` | 测试包标记 |
| `ai-service/tests/services/test_chat_service.py` | gRPC 服务测试 |
| `server/rpc/chat_service.pb.go` | protoc 生成 |
| `server/rpc/chat_service_grpc.pb.go` | protoc 生成 |
| `server/internal/handler/chat/chat_stream_handler.go` | SSE handler |
| `server/internal/logic/chat/chat_stream_logic.go` | 流式对话编排逻辑 |

### 修改文件

| 文件 | 改动 |
|------|------|
| `scripts/proto-gen.sh` | 添加 Go source_relative 选项 + Python import 修复 |
| `ai-service/app/main.py` | 从 CLI 测试改为 gRPC 服务器启动 |
| `server/internal/config/config.go` | AiService 增加 Timeout 字段 |
| `server/etc/aichat.yaml` | AiService 增加 Timeout 配置 |
| `server/internal/svc/service_context.go` | 添加 gRPC 连接 |
| `server/aichat.go` | 关闭 gRPC 连接 |
| `server/internal/handler/routes.go` | 添加 SSE 聊天路由 |
| `server/internal/types/types.go` | 添加 ChatStreamRequest |
| `server/common/errors/errors.go` | 添加 AI 服务错误码 |
| `server/model/message/messages_model.go` | 添加 FindRecentByConversationId |

---

## Task 1: Proto 定义 + 代码生成

**Files:**
- Create: `ai-service/proto/chat_service.proto`
- Modify: `scripts/proto-gen.sh`

- [ ] **Step 1: 创建 proto 文件**

创建 `ai-service/proto/` 目录和 `chat_service.proto`：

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
}

message Message {
  string role = 1;
  string content = 2;
}

message ChatResponse {
  oneof payload {
    string chunk = 1;
    string error = 2;
  }
}
```

- [ ] **Step 2: 更新 proto-gen.sh**

修改 `scripts/proto-gen.sh`，添加 Go source_relative 选项和 Python import 修复：

```bash
#!/bin/bash
# 生成 Go 和 Python 的 gRPC 代码

set -e

PROTO_DIR="ai-service/proto"
GO_OUT="server/rpc"
PY_OUT="ai-service/app/generated"

mkdir -p $GO_OUT $PY_OUT

if [ -d "$PROTO_DIR" ] && [ "$(ls -A $PROTO_DIR/*.proto 2>/dev/null)" ]; then
    protoc --go_out=$GO_OUT --go_opt=paths=source_relative \
           --go-grpc_out=$GO_OUT --go-grpc_opt=paths=source_relative \
           --python_out=$PY_OUT --grpc_python_out=$PY_OUT \
           -I$PROTO_DIR $PROTO_DIR/*.proto

    # 创建 __init__.py
    touch $PY_OUT/__init__.py

    # 修复 Python gRPC 生成代码的 import（使用相对导入）
    for f in $PY_OUT/*_grpc.py; do
        if [ -f "$f" ]; then
            sed -i.bak 's/^import \([a-z_]*\)_pb2/from . import \1_pb2/' "$f" && rm -f "${f}.bak"
        fi
    done

    echo "✅ Proto files generated successfully!"
else
    echo "⚠️  No .proto files found in $PROTO_DIR"
fi
```

- [ ] **Step 3: 安装 protoc Go 插件（如未安装）**

```bash
go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
```

确认 `$GOPATH/bin` 或 `$HOME/go/bin` 在 PATH 中。

- [ ] **Step 4: 运行代码生成**

```bash
make proto
```

Expected: `✅ Proto files generated successfully!`

- [ ] **Step 5: 验证生成文件**

确认以下文件存在：

```bash
ls server/rpc/chat_service.pb.go server/rpc/chat_service_grpc.pb.go
ls ai-service/app/generated/chat_service_pb2.py ai-service/app/generated/chat_service_pb2_grpc.py
ls ai-service/app/generated/__init__.py
```

- [ ] **Step 6: 提交**

```bash
git add ai-service/proto/ scripts/proto-gen.sh server/rpc/ ai-service/app/generated/
git commit -m "feat: add chat service proto definition and generated code"
```

---

## Task 2: Python gRPC 服务（TDD）

**Files:**
- Create: `ai-service/app/services/__init__.py`
- Create: `ai-service/app/services/chat_service.py`
- Create: `ai-service/tests/services/__init__.py`
- Create: `ai-service/tests/services/test_chat_service.py`
- Modify: `ai-service/app/main.py`

- [ ] **Step 1: 创建目录和包文件**

```bash
mkdir -p ai-service/app/services ai-service/tests/services
touch ai-service/app/services/__init__.py ai-service/tests/services/__init__.py
```

- [ ] **Step 2: 写测试**

创建 `ai-service/tests/services/test_chat_service.py`：

```python
from unittest.mock import MagicMock

import pytest

from app.generated import chat_service_pb2
from app.llm.client import LLMError
from app.services.chat_service import ChatServiceServicer


def make_request(system_prompt, history, user_message):
    req = chat_service_pb2.ChatRequest()
    req.system_prompt = system_prompt
    req.user_message = user_message
    for h in history:
        msg = chat_service_pb2.Message(role=h["role"], content=h["content"])
        req.history.append(msg)
    return req


@pytest.fixture
def mock_engine():
    return MagicMock()


@pytest.fixture
def servicer(mock_engine):
    return ChatServiceServicer(mock_engine)


@pytest.mark.asyncio
async def test_chat_stream_normal(servicer, mock_engine):
    """正常流式对话：yield 多个 chunk"""

    async def fake_stream(system_prompt, history, user_message):
        yield "你"
        yield "好"

    mock_engine.chat_stream = fake_stream
    request = make_request("你是李白", [], "你好")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 2
    assert responses[0].chunk == "你"
    assert responses[1].chunk == "好"


@pytest.mark.asyncio
async def test_chat_stream_with_history(servicer, mock_engine):
    """带历史消息的对话"""

    async def fake_stream(system_prompt, history, user_message):
        assert len(history) == 2
        assert history[0]["role"] == "user"
        yield "好的"

    mock_engine.chat_stream = fake_stream
    history = [{"role": "user", "content": "你好"}, {"role": "assistant", "content": "你好啊"}]
    request = make_request("你是李白", history, "今天天气如何？")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 1
    assert responses[0].chunk == "好的"


@pytest.mark.asyncio
async def test_chat_stream_llm_error(servicer, mock_engine):
    """LLM 错误时先 yield 已有 chunk，再 yield error"""

    async def fake_stream(system_prompt, history, user_message):
        yield "部分"
        raise LLMError("API rate limit", retryable=True)

    mock_engine.chat_stream = fake_stream
    request = make_request("system", [], "hi")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 2
    assert responses[0].chunk == "部分"
    assert responses[1].error == "API rate limit"


@pytest.mark.asyncio
async def test_chat_stream_empty_response(servicer, mock_engine):
    """空历史 + 正常响应"""

    async def fake_stream(system_prompt, history, user_message):
        assert history == []
        yield "你好"

    mock_engine.chat_stream = fake_stream
    request = make_request("system", [], "hi")
    context = MagicMock()

    responses = []
    async for resp in servicer.ChatStream(request, context):
        responses.append(resp)

    assert len(responses) == 1
    assert responses[0].chunk == "你好"
```

- [ ] **Step 3: 运行测试验证失败**

```bash
cd ai-service && uv run pytest tests/services/test_chat_service.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.services.chat_service'`

- [ ] **Step 4: 实现 ChatServiceServicer**

创建 `ai-service/app/services/chat_service.py`：

```python
import logging

from app.generated import chat_service_pb2, chat_service_pb2_grpc
from app.core.dialogue_engine import DialogueEngine
from app.llm.client import LLMError

logger = logging.getLogger(__name__)


class ChatServiceServicer(chat_service_pb2_grpc.ChatServiceServicer):
    """gRPC 服务：包装 DialogueEngine，暴露流式 ChatStream RPC。"""

    def __init__(self, dialogue_engine: DialogueEngine):
        self._engine = dialogue_engine

    async def ChatStream(self, request, context):
        history = [{"role": msg.role, "content": msg.content} for msg in request.history]
        try:
            async for chunk in self._engine.chat_stream(
                system_prompt=request.system_prompt,
                history=history,
                user_message=request.user_message,
            ):
                yield chat_service_pb2.ChatResponse(chunk=chunk)
        except LLMError as e:
            logger.warning("LLM error in ChatStream: %s", e)
            yield chat_service_pb2.ChatResponse(error=str(e))
        except Exception as e:
            logger.exception("Unexpected error in ChatStream")
            yield chat_service_pb2.ChatResponse(error=f"内部错误: {e}")
```

- [ ] **Step 5: 运行测试验证通过**

```bash
cd ai-service && uv run pytest tests/services/test_chat_service.py -v
```

Expected: 4 tests PASSED

- [ ] **Step 6: 改造 main.py 启动 gRPC 服务器**

修改 `ai-service/app/main.py`：

```python
"""AI Chat Service — gRPC 服务器 + 交互式测试入口"""
import argparse
import asyncio

from grpc import aio

from app.core.dialogue_engine import DialogueEngine
from app.generated import chat_service_pb2_grpc
from app.llm import LLMClient, LLMConfig
from app.services.chat_service import ChatServiceServicer


async def serve_grpc(port: int = 50051):
    """启动 gRPC 服务器。"""
    config = LLMConfig()
    client = LLMClient(config)
    engine = DialogueEngine(client)

    server = aio.server()
    chat_service_pb2_grpc.add_ChatServiceServicer_to_server(
        ChatServiceServicer(engine), server,
    )
    server.add_insecure_port(f"[::]:{port}")
    await server.start()
    print(f"gRPC server started on port {port}")
    await server.wait_for_termination()


async def interactive_chat():
    """交互式命令行测试：输入消息 → 流式打印回复。"""
    config = LLMConfig()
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

        messages = (
            [{"role": "system", "content": system_prompt}]
            + history[-20:]
            + [{"role": "user", "content": user_input}]
        )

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
    parser = argparse.ArgumentParser(description="AI Chat Service")
    parser.add_argument("--test", action="store_true", help="运行交互式命令行测试")
    parser.add_argument("--port", type=int, default=50051, help="gRPC 服务端口")
    args = parser.parse_args()

    if args.test:
        asyncio.run(interactive_chat())
    else:
        asyncio.run(serve_grpc(args.port))


if __name__ == "__main__":
    main()
```

- [ ] **Step 7: 验证 gRPC 服务器能启动**

```bash
cd ai-service && timeout 3 uv run python -m app.main --port 50051 || true
```

Expected: 输出 `gRPC server started on port 50051`（超时退出正常）

- [ ] **Step 8: 运行全部测试确认无回归**

```bash
cd ai-service && uv run pytest -v
```

Expected: 所有测试 PASSED（core + services）

- [ ] **Step 9: 提交**

```bash
git add ai-service/app/services/ ai-service/tests/services/ ai-service/app/main.py
git commit -m "feat(ai-service): add gRPC chat service with tests"
```

---

## Task 3: Go Config + Model + gRPC Client

**Files:**
- Modify: `server/common/errors/errors.go`
- Modify: `server/internal/config/config.go`
- Modify: `server/etc/aichat.yaml`
- Modify: `server/internal/svc/service_context.go`
- Modify: `server/aichat.go`
- Modify: `server/model/message/messages_model.go`
- Modify: `server/internal/types/types.go`

- [ ] **Step 1: 添加 AI 服务错误码**

在 `server/common/errors/errors.go` 中：

1. 添加错误码常量（在 `CodeConversationForbidden` 之后）：

```go
CodeAIServiceUnavailable Code = 5001
CodeAIServiceError       Code = 5002
```

2. 添加预定义错误变量（在 `ErrConversationForbidden` 之后）：

```go
ErrAIServiceUnavailable = New(CodeAIServiceUnavailable, "AI 服务暂时不可用")
ErrAIServiceError       = New(CodeAIServiceError, "AI 服务响应异常")
```

3. 在 `HTTPStatus` 函数的 switch 中添加（在 `CodeConversationForbidden` case 之后）：

```go
case CodeAIServiceUnavailable, CodeAIServiceError:
    return http.StatusServiceUnavailable
```

- [ ] **Step 2: 扩展 Config**

修改 `server/internal/config/config.go`，将 `AiService` 结构体扩展为：

```go
// AI 服务配置
AiService struct {
    Host    string
    Timeout int64
}
```

- [ ] **Step 3: 更新 YAML 配置**

修改 `server/etc/aichat.yaml`，将 AiService 部分改为：

```yaml
# AI 服务配置
AiService:
  Host: localhost:50051
  Timeout: 60
```

- [ ] **Step 4: 添加 FindRecentByConversationId 到 MessagesModel**

修改 `server/model/message/messages_model.go`：

1. 在 `MessagesModel` interface 中添加方法（在 `DeleteByConversationId` 之后）：

```go
FindRecentByConversationId(ctx context.Context, conversationId int64, limit int) ([]*Messages, error)
```

2. 添加实现（在 `DeleteByConversationId` 方法之后）：

```go
func (m *customMessagesModel) FindRecentByConversationId(ctx context.Context, conversationId int64, limit int) ([]*Messages, error) {
    query := `SELECT id, conversation_id, role, content, skill_data, created_at FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?`
    var messages []*Messages
    err := m.QueryRowsNoCacheCtx(ctx, &messages, query, conversationId, limit)
    if err != nil {
        return nil, err
    }
    // 反转为时间正序（最旧在前）
    for i, j := 0, len(messages)-1; i < j; i, j = i+1, j-1 {
        messages[i], messages[j] = messages[j], messages[i]
    }
    return messages, nil
}
```

- [ ] **Step 5: 添加请求类型**

在 `server/internal/types/types.go` 末尾添加：

```go
type ChatStreamRequest struct {
    Id      int64  `path:"id"`
    Content string `json:"content" validate:"required"`
}
```

- [ ] **Step 6: 更新 ServiceContext 添加 gRPC 连接**

修改 `server/internal/svc/service_context.go`：

1. 替换 import 块为：

```go
import (
	"fmt"

	"ai-chat/internal/config"
	"ai-chat/model/character"
	"ai-chat/model/conversation"
	"ai-chat/model/message"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/logx"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)
```

2. 在 `ServiceContext` struct 中添加 `AiServiceConn` 字段：

```go
type ServiceContext struct {
	Config             config.Config
	UsersModel         user.UsersModel
	CharactersModel    character.CharactersModel
	ConversationsModel conversation.ConversationsModel
	MessagesModel      message.MessagesModel
	AiServiceConn      *grpc.ClientConn
}
```

3. 在 `NewServiceContext` 函数中添加 gRPC 连接（在 return 之前）：

```go
func NewServiceContext(c config.Config) *ServiceContext {
	conn := sqlx.NewMysql(c.DataSource)

	aiConn, err := grpc.Dial(
		c.AiService.Host,
		grpc.WithTransportCredentials(insecure.NewCredentials()),
	)
	if err != nil {
		logx.Must(fmt.Errorf("failed to connect AI service: %w", err))
	}

	return &ServiceContext{
		Config:             c,
		UsersModel:         user.NewUsersModel(conn, c.Cache),
		CharactersModel:    character.NewCharactersModel(conn, c.Cache),
		ConversationsModel: conversation.NewConversationsModel(conn, c.Cache),
		MessagesModel:      message.NewMessagesModel(conn, c.Cache),
		AiServiceConn:      aiConn,
	}
}
```

- [ ] **Step 7: 更新 aichat.go 关闭 gRPC 连接**

修改 `server/aichat.go`，在 `server.Stop()` 前添加 gRPC 连接关闭：

```go
ctx := svc.NewServiceContext(c)
defer ctx.AiServiceConn.Close()
```

完整 main 函数应为：

```go
func main() {
	flag.Parse()

	var c config.Config
	conf.MustLoad(*configFile, &c)

	server := rest.MustNewServer(c.RestConf)
	defer server.Stop()

	ctx := svc.NewServiceContext(c)
	defer ctx.AiServiceConn.Close()

	handler.RegisterHandlers(server, ctx)

	// 静态文件服务 - 角色头像
	server.AddRoutes(
		[]rest.Route{
			{
				Method:  http.MethodGet,
				Path:    "/static/avatars/:filename",
				Handler: http.StripPrefix("/static/avatars/", http.FileServer(http.Dir("./assets/avatars"))).ServeHTTP,
			},
		},
	)

	fmt.Printf("Starting server at %s:%d...\n", c.Host, c.Port)
	server.Start()
}
```

- [ ] **Step 8: 运行 go mod tidy + 编译验证**

```bash
cd server && go mod tidy && go build ./...
```

Expected: 编译成功，无错误

- [ ] **Step 9: 提交**

```bash
git add server/ go.sum
git commit -m "feat(server): add gRPC client config, AI service error codes, and message model update"
```

---

## Task 4: Go SSE Handler + Logic

**Files:**
- Create: `server/internal/handler/chat/chat_stream_handler.go`
- Create: `server/internal/logic/chat/chat_stream_logic.go`
- Modify: `server/internal/handler/routes.go`

- [ ] **Step 1: 创建目录**

```bash
mkdir -p server/internal/handler/chat server/internal/logic/chat
```

- [ ] **Step 2: 创建 SSE Handler**

创建 `server/internal/handler/chat/chat_stream_handler.go`：

```go
package chat

import (
	"net/http"

	"ai-chat/common/errors"
	"ai-chat/common/response"
	"ai-chat/common/validator"
	"ai-chat/internal/logic/chat"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func ChatStreamHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.ChatStreamRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}
		if err := validator.Validate(&req); err != nil {
			response.Write(w, nil, errors.New(errors.CodeParamError, err.Error()))
			return
		}

		l := chat.NewChatStreamLogic(r.Context(), svcCtx)
		l.ChatStream(&req, w)
	}
}
```

- [ ] **Step 3: 创建 Chat Stream Logic**

创建 `server/internal/logic/chat/chat_stream_logic.go`：

```go
package chat

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"time"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	msgModel "ai-chat/model/message"
	rpc "ai-chat/rpc"

	"github.com/zeromicro/go-zero/core/logx"
	"google.golang.org/grpc"
)

type ChatStreamLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewChatStreamLogic(ctx context.Context, svcCtx *svc.ServiceContext) *ChatStreamLogic {
	return &ChatStreamLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

type sseEvent struct {
	Type      string `json:"type"`
	Content   string `json:"content,omitempty"`
	Code      int    `json:"code,omitempty"`
	Message   string `json:"message,omitempty"`
	MessageId int64  `json:"messageId,omitempty"`
}

func (l *ChatStreamLogic) ChatStream(req *types.ChatStreamRequest, w http.ResponseWriter) {
	// 1. 获取 userId
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		response.Write(w, nil, errors.ErrTokenInvalid)
		return
	}

	// 2. 校验会话归属
	conv, err := l.svcCtx.ConversationsModel.FindOne(l.ctx, req.Id)
	if err != nil {
		if err == sql.ErrNoRows {
			response.Write(w, nil, errors.ErrConversationNotFound)
			return
		}
		l.Errorf("failed to find conversation: %v", err)
		response.Write(w, nil, errors.ErrInternalError)
		return
	}
	if conv.UserId != userId {
		response.Write(w, nil, errors.ErrConversationForbidden)
		return
	}

	// 3. 查角色获取 system_prompt
	character, err := l.svcCtx.CharactersModel.FindOne(l.ctx, conv.CharacterId)
	if err != nil {
		l.Errorf("failed to find character: %v", err)
		response.Write(w, nil, errors.ErrInternalError)
		return
	}
	systemPrompt := ""
	if character.SystemPrompt.Valid {
		systemPrompt = character.SystemPrompt.String
	}

	// 4. 查最近消息作为 history（不含当前用户消息）
	recentMsgs, err := l.svcCtx.MessagesModel.FindRecentByConversationId(l.ctx, req.Id, 20)
	if err != nil {
		l.Errorf("failed to find recent messages: %v", err)
		response.Write(w, nil, errors.ErrInternalError)
		return
	}

	// 5. 插入用户消息
	_, err = l.svcCtx.MessagesModel.Insert(l.ctx, &msgModel.Messages{
		ConversationId: req.Id,
		Role:           "user",
		Content:        req.Content,
	})
	if err != nil {
		l.Errorf("failed to insert user message: %v", err)
		response.Write(w, nil, errors.ErrInternalError)
		return
	}

	// 6. 设置 SSE Header（此后错误只能走 SSE event）
	w.Header().Set("Content-Type", "text/event-stream")
	w.Header().Set("Cache-Control", "no-cache")
	w.Header().Set("Connection", "keep-alive")
	w.WriteHeader(http.StatusOK)
	if f, ok := w.(http.Flusher); ok {
		f.Flush()
	}

	// 7. 构建 gRPC 请求
	var historyProto []*rpc.Message
	for _, msg := range recentMsgs {
		historyProto = append(historyProto, &rpc.Message{
			Role:    msg.Role,
			Content: msg.Content,
		})
	}

	timeout := l.svcCtx.Config.AiService.Timeout
	if timeout <= 0 {
		timeout = 60
	}
	ctx, cancel := context.WithTimeout(l.ctx, time.Duration(timeout)*time.Second)
	defer cancel()

	client := rpc.NewChatServiceClient(l.svcCtx.AiServiceConn)
	stream, err := client.ChatStream(ctx, &rpc.ChatRequest{
		SystemPrompt: systemPrompt,
		History:      historyProto,
		UserMessage:  req.Content,
	})
	if err != nil {
		l.Errorf("failed to call AI service: %v", err)
		writeSSE(w, sseEvent{Type: "error", Code: int(errors.CodeAIServiceUnavailable), Message: "AI 服务暂时不可用"})
		return
	}

	// 8. 逐 chunk 写 SSE
	var fullContent string
	for {
		resp, err := stream.Recv()
		if err == io.EOF {
			break
		}
		if err != nil {
			l.Errorf("gRPC stream error: %v", err)
			writeSSE(w, sseEvent{Type: "error", Code: int(errors.CodeAIServiceError), Message: "AI 服务响应异常"})
			return
		}

		switch p := resp.Payload.(type) {
		case *rpc.ChatResponse_Chunk:
			fullContent += p.Chunk
			writeSSE(w, sseEvent{Type: "chunk", Content: p.Chunk})
		case *rpc.ChatResponse_Error:
			l.Errorf("AI service error: %s", p.Error)
			writeSSE(w, sseEvent{Type: "error", Code: int(errors.CodeAIServiceError), Message: p.Error})
			return
		}
	}

	// 9. 插入助手消息
	result, err := l.svcCtx.MessagesModel.Insert(l.ctx, &msgModel.Messages{
		ConversationId: req.Id,
		Role:           "assistant",
		Content:        fullContent,
	})
	if err != nil {
		l.Errorf("failed to insert assistant message: %v", err)
		// 消息已流式返回给用户，这里只记录日志
	}

	// 10. 写 done event
	var msgId int64
	if result != nil {
		msgId, _ = result.LastInsertId()
	}
	writeSSE(w, sseEvent{Type: "done", MessageId: msgId})
}

func writeSSE(w http.ResponseWriter, event sseEvent) {
	data, _ := json.Marshal(event)
	fmt.Fprintf(w, "data: %s\n\n", data)
	if f, ok := w.(http.Flusher); ok {
		f.Flush()
	}
}
```

- [ ] **Step 4: 添加路由**

修改 `server/internal/handler/routes.go`：

1. 在 import 中添加：

```go
chat "ai-chat/internal/handler/chat"
```

2. 在 JWT 保护的 conversations 路由组中添加路由（在 `conversations/:id/messages` 路由之后）：

```go
{
    // SSE 流式聊天
    Method:  http.MethodPost,
    Path:    "/conversations/:id/chat",
    Handler: chat.ChatStreamHandler(serverCtx),
},
```

- [ ] **Step 5: 编译验证**

```bash
cd server && go mod tidy && go build ./...
```

Expected: 编译成功

- [ ] **Step 6: 提交**

```bash
git add server/internal/handler/ server/internal/logic/
git commit -m "feat(server): add SSE chat stream handler and logic"
```

---

## Task 5: 端到端验证

- [ ] **Step 1: 启动基础设施**

```bash
make infra
```

- [ ] **Step 2: 启动 AI 服务**

```bash
cd ai-service && uv run python -m app.main --port 50051
```

确认输出 `gRPC server started on port 50051`，保持运行。

- [ ] **Step 3: 启动 Go server（新终端）**

```bash
cd server && go run aichat.go -f etc/aichat.yaml
```

确认输出 `Starting server at 0.0.0.0:8000...`，保持运行。

- [ ] **Step 4: 获取 JWT Token**

```bash
TOKEN=$(curl -s http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"123456"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['token'])")
echo "Token: $TOKEN"
```

- [ ] **Step 5: 创建会话**

```bash
CONV_ID=$(curl -s http://localhost:8000/api/v1/conversations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"characterId":1}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")
echo "Conversation ID: $CONV_ID"
```

- [ ] **Step 6: 测试 SSE 流式聊天**

```bash
curl -N http://localhost:8000/api/v1/conversations/$CONV_ID/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"content":"你好，请介绍一下你自己"}'
```

Expected: 流式输出 SSE events：
```
data: {"type":"chunk","content":"你"}
data: {"type":"chunk","content":"好"}
...
data: {"type":"done","messageId":2}
```

- [ ] **Step 7: 验证消息持久化**

```bash
curl -s http://localhost:8000/api/v1/conversations/$CONV_ID/messages?limit=10 \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

Expected: 包含 user 和 assistant 两条消息

- [ ] **Step 8: 测试错误场景**

1. 无效 Token：
```bash
curl http://localhost:8000/api/v1/conversations/$CONV_ID/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer invalid" \
  -d '{"content":"test"}'
```
Expected: `{"code":1004,"message":"Token无效"}`

2. 不存在的会话：
```bash
curl http://localhost:8000/api/v1/conversations/99999/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"content":"test"}'
```
Expected: `{"code":3001,"message":"会话不存在"}`

- [ ] **Step 9: 停止服务并提交**

停止 Go server 和 AI service（Ctrl+C）。

更新 CLAUDE.md 进展状态：Phase 3.4 完成。
