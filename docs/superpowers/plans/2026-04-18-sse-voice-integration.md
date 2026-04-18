# Phase 4.2: Go 后端 SSE 语音集成 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 Go 后端的 SSE 流式聊天中集成 TTS 语音，让前端同时接收文本和音频事件。

**Architecture:** 查询角色关联的 voice 表获取 voice_type，传给 gRPC ChatRequest；ai-service 返回的 sentence_text 和 audio_chunk 通过 SSE 新事件类型转发给前端。改动集中在 3 个文件。

**Tech Stack:** Go 1.21+, Go-Zero 1.5.x, gRPC, goctl

---

## File Structure

| File | Operation | Responsibility |
|------|-----------|----------------|
| `server/model/voice/` | Create (goctl) | Voice 表 CRUD model |
| `server/internal/svc/service_context.go` | Modify | 注册 VoiceModel |
| `server/internal/logic/chat/chat_stream_logic.go` | Modify | voice 查询 + gRPC voice_type + SSE 音频事件 |

---

### Task 1: Generate Voice Model

**Files:**
- Create: `server/model/voice/voices_model_gen.go` (goctl 生成)
- Create: `server/model/voice/voices_model.go` (goctl 生成)
- Create: `server/model/voice/vars.go` (goctl 生成)

- [ ] **Step 1: Run goctl to generate voice model**

Run from `server/` directory:

```bash
cd /Users/luxiao/project/ai-chat/server && goctl model mysql ddl -src ../deploy/sql/tables/voice.sql -dir model/voice --style go_zero -cache
```

This generates 3 files following the existing pattern (same as `model/character/`, `model/user/`, etc.):
- `model/voice/voices_model_gen.go` — auto-generated CRUD (Insert, FindOne, Update, Delete) with cache
- `model/voice/voices_model.go` — custom model interface + `NewVoicesModel()` constructor
- `model/voice/vars.go` — error variables

The generated `Voices` struct will be:

```go
type Voices struct {
    Id          int64     `db:"id"`
    Type        string    `db:"type"`
    Description string    `db:"description"`
    CreatedAt   time.Time `db:"created_at"`
    UpdatedAt   time.Time `db:"updated_at"`
}
```

- [ ] **Step 2: Verify compilation**

Run:
```bash
cd /Users/luxiao/project/ai-chat/server && go build ./model/voice/...
```

Expected: no errors

- [ ] **Step 3: Run go mod tidy**

Run:
```bash
cd /Users/luxiao/project/ai-chat/server && go mod tidy
```

- [ ] **Step 4: Commit**

```bash
git add server/model/voice/
git commit -m "feat(server): generate voice model with goctl"
```

---

### Task 2: Wire VoiceModel into ServiceContext

**Files:**
- Modify: `server/internal/svc/service_context.go`

- [ ] **Step 1: Add voice import and field to ServiceContext**

The current file is at `server/internal/svc/service_context.go`. Make these changes:

Add import:
```go
"ai-chat/model/voice"
```

Add field to `ServiceContext` struct:
```go
VoiceModel voice.VoicesModel
```

Add initialization in `NewServiceContext` return struct:
```go
VoiceModel: voice.NewVoicesModel(conn, c.Cache),
```

The complete modified file:

```go
package svc

import (
	"fmt"

	"ai-chat/internal/config"
	"ai-chat/model/character"
	"ai-chat/model/conversation"
	"ai-chat/model/message"
	"ai-chat/model/user"
	"ai-chat/model/voice"

	"github.com/zeromicro/go-zero/core/logx"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

type ServiceContext struct {
	Config             config.Config
	UsersModel         user.UsersModel
	CharactersModel    character.CharactersModel
	ConversationsModel conversation.ConversationsModel
	MessagesModel      message.MessagesModel
	VoiceModel         voice.VoicesModel
	AiServiceConn      *grpc.ClientConn
}

func NewServiceContext(c config.Config) *ServiceContext {
	conn := sqlx.NewMysql(c.DataSource)

	aiConn, err := grpc.NewClient(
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
		VoiceModel:         voice.NewVoicesModel(conn, c.Cache),
		AiServiceConn:      aiConn,
	}
}
```

- [ ] **Step 2: Verify compilation**

Run:
```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add server/internal/svc/service_context.go
git commit -m "feat(server): wire VoiceModel into ServiceContext"
```

---

### Task 3: Integrate TTS into chat_stream_logic

**Files:**
- Modify: `server/internal/logic/chat/chat_stream_logic.go`

This task adds 3 changes to `chat_stream_logic.go`:
1. Query voice_type from character's voice_id
2. Pass voice_type to gRPC ChatRequest
3. Handle audio/sentence SSE events

- [ ] **Step 1: Add import for base64 encoding**

In the import block, add:
```go
"encoding/base64"
```

- [ ] **Step 2: Add voice lookup after character fetch (after line 82)**

After the `systemPrompt += ...` line (line 82, the TTS-friendly constraint), insert voice lookup:

```go
	// 查询角色音色
	var voiceType string
	if character.VoiceId.Valid {
		v, err := l.svcCtx.VoiceModel.FindOne(l.ctx, character.VoiceId.Int64)
		if err != nil {
			l.Errorf("failed to find voice: %v", err)
		} else {
			voiceType = v.Type
		}
	}
```

- [ ] **Step 3: Pass voice_type to gRPC ChatRequest**

Change the ChatRequest construction (currently lines 130-134) from:

```go
		stream, err := client.ChatStream(ctx, &rpc.ChatRequest{
			SystemPrompt: systemPrompt,
			History:      historyProto,
			UserMessage:  req.Content,
		})
```

to:

```go
		stream, err := client.ChatStream(ctx, &rpc.ChatRequest{
			SystemPrompt: systemPrompt,
			History:      historyProto,
			UserMessage:  req.Content,
			VoiceType:    voiceType,
		})
```

- [ ] **Step 4: Add audio/sentence case handlers in switch**

In the `switch p := resp.Payload.(type)` block (currently lines 154-162), add two new cases after the `*rpc.ChatResponse_Error` case:

```go
			case *rpc.ChatResponse_SentenceText:
				writeSSE(w, sseEvent{Type: "sentence", Content: p.SentenceText})
			case *rpc.ChatResponse_AudioChunk:
				encoded := base64.StdEncoding.EncodeToString(p.AudioChunk)
				writeSSE(w, sseEvent{Type: "audio", Content: encoded})
```

- [ ] **Step 5: Verify the complete file compiles**

Run:
```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

Expected: no errors

- [ ] **Step 6: Commit**

```bash
git add server/internal/logic/chat/chat_stream_logic.go
git commit -m "feat(server): integrate TTS into SSE chat stream"
```

---

### Task 4: End-to-end verification

This task verifies the full pipeline works: character with voice → Go backend queries voice_type → gRPC with voice_type → SSE returns audio events.

- [ ] **Step 1: Start infrastructure**

```bash
cd /Users/luxiao/project/ai-chat && make infra
```

- [ ] **Step 2: Start AI service (in a separate terminal)**

```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run python -m app.main
```

Expected: `gRPC server started on port 50051`

- [ ] **Step 3: Start Go backend (in a separate terminal)**

```bash
cd /Users/luxiao/project/ai-chat/server && go run aichat.go -f etc/aichat.yaml
```

Expected: `Starting server at 0.0.0.0:8000`

- [ ] **Step 4: Test SSE chat with a character that has voice (李白, voice_id=33)**

Use curl to test. First login to get a token, then create a conversation with 李白 (character_id=1), and send a chat message:

```bash
# Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"test123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['token'])")

# Create conversation
CONV_ID=$(curl -s -X POST http://localhost:8000/api/v1/conversations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"characterId":1}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['id'])")

# Send chat and watch SSE events
curl -N -X POST "http://localhost:8000/api/v1/conversations/$CONV_ID/chat" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"content":"你好，请自我介绍"}'
```

Expected SSE output includes:
```
data: {"type":"chunk","content":"你"}
data: {"type":"chunk","content":"好"}
data: {"type":"chunk","content":"。"}
data: {"type":"sentence","content":"你好。"}
data: {"type":"audio","content":"//uQxAA...base64 MP3 data..."}
data: {"type":"chunk","content":"我"}
...
data: {"type":"done","messageId":123}
```

Key things to verify:
- `chunk` events appear (text typewriter)
- `sentence` events appear (complete sentences)
- `audio` events appear with base64-encoded content (long strings)
- `done` event appears at the end
- No errors in Go backend or ai-service logs

- [ ] **Step 5: Verify graceful degradation (character without voice)**

If there's a character without voice_id set, or voice lookup fails, the SSE stream should still work with only `chunk` + `done` events (no `sentence` or `audio`).

- [ ] **Step 6: Update CLAUDE.md progress**

Mark Phase 4.2 as complete in both `CLAUDE.md` and `server/CLAUDE.md`.
