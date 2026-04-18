# Phase 4.2: Go 后端 SSE 语音集成设计

## 目标

在 Go 后端的 SSE 流式聊天链路中集成 TTS 语音，使前端能同时接收文本（打字机）和音频（语音播报）。

## 背景

Phase 4.1 已在 ai-service 中完成 TTS 适配层，gRPC ChatStream 支持在 voice_type 非空时返回 `audio_chunk`（MP3 bytes）和 `sentence_text`（完整句子）事件。Go 后端当前只处理 `chunk` 和 `error`，需要扩展。

## 改动范围

| 文件 | 操作 | 说明 |
|------|------|------|
| `model/voice/` | 新建 | goctl 从 DDL 生成 VoiceModel |
| `internal/svc/service_context.go` | 修改 | 添加 VoiceModel 字段和初始化 |
| `internal/logic/chat/chat_stream_logic.go` | 修改 | 查 voice_type、传 gRPC、转发音频 SSE |

不涉及前端、API 定义、数据库 schema 变更。

## 详细设计

### 1. Voice Model 生成

用 goctl 从现有 DDL 生成：

```bash
goctl model mysql ddl -src ../deploy/sql/tables/voice.sql -dir model/voice --style go_zero -cache
```

生成的 `VoicesModel` 接口包含 `FindOne(ctx, id)` 方法，返回 `Voices` 结构体（含 `Type` 字段）。

### 2. ServiceContext 扩展

```go
type ServiceContext struct {
    // ... 现有字段
    VoiceModel voice.VoicesModel
}
```

在 `NewServiceContext` 中初始化：`VoiceModel: voice.NewVoicesModel(conn, c.Cache)`

### 3. chat_stream_logic.go 改动

#### 3.1 查询 voice_type

在查到 character 之后（步骤3），新增 voice 查询：

```go
var voiceType string
if character.VoiceId.Valid {
    voice, err := l.svcCtx.VoiceModel.FindOne(l.ctx, character.VoiceId.Int64)
    if err != nil {
        l.Errorf("failed to find voice: %v", err)
        // voice 查询失败不阻塞聊天，继续但不带 TTS
    } else {
        voiceType = voice.Type
    }
}
```

voice 查询失败时降级为纯文本模式（不返回错误），保证聊天功能不受影响。

#### 3.2 传递 voice_type 给 gRPC

构建 ChatRequest 时加入 VoiceType：

```go
stream, err := client.ChatStream(ctx, &rpc.ChatRequest{
    SystemPrompt: systemPrompt,
    History:      historyProto,
    UserMessage:  req.Content,
    VoiceType:    voiceType,
})
```

#### 3.3 处理音频响应

在 `stream.Recv()` 循环的 switch 中新增两个 case：

```go
case *rpc.ChatResponse_SentenceText:
    writeSSE(w, sseEvent{Type: "sentence", Content: p.SentenceText})
case *rpc.ChatResponse_AudioChunk:
    encoded := base64.StdEncoding.EncodeToString(p.AudioChunk)
    writeSSE(w, sseEvent{Type: "audio", Content: encoded})
```

需新增 `import "encoding/base64"`。

### 4. SSE 事件流

TTS 启用时，完整事件流如下：

```
data: {"type":"chunk","content":"你好。"}
data: {"type":"sentence","content":"你好。"}
data: {"type":"audio","content":"//uQxAA...base64编码的MP3..."}
data: {"type":"chunk","content":"我是李白。"}
data: {"type":"sentence","content":"我是李白。"}
data: {"type":"audio","content":"//uQxAA...base64编码的MP3..."}
data: {"type":"done","messageId":123}
```

TTS 未启用时（角色无音色），事件流与现在完全一致（只有 chunk + done）。

### 5. TTS 阻塞分析

ai-service 中，文本 chunk 在 TTS 调用之前就已经通过 gRPC 发出。TTS 阻塞只发生在句子之间（~200-500ms），不影响当前句子的打字机效果。

### 6. 错误处理

| 场景 | 处理方式 |
|------|----------|
| character 无 voice_id | voiceType 为空，TTS 不启用 |
| voice 查询失败 | 日志警告，降级为纯文本 |
| TTS 合成失败（ai-service 层） | ai-service 已隔离，不返回 audio/sentence 事件 |

## 不做什么

- 不改 API 定义（`ChatStreamRequest` 不变，voice_type 由后端自动从角色配置获取）
- 不改数据库 schema
- 不改 ai-service
- 不涉及前端
