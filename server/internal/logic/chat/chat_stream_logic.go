package chat

import (
	"context"
	"database/sql"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"time"

	"ai-chat/common/errors"
	"ai-chat/common/response"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	msgModel "ai-chat/model/message"
	rpc "ai-chat/rpc"

	"github.com/zeromicro/go-zero/core/logx"
)

type ChatStreamLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// SSE 流式聊天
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
	// 追加 TTS 友好约束：禁止动作神态等非语言描写
	systemPrompt += "\n\n重要约束：你的回复将被语音播报，因此只能包含角色说出的纯对话内容。禁止使用括号、星号或任何格式包裹的动作描写、神态描写、心理描写或环境描写（如*微笑*、（叹气）、[低声]等）。只输出角色说的话。"

	// 查询角色音色
	var voiceType string
	if character.VoiceId.Valid {
		v, err := l.svcCtx.VoiceModel.FindOne(l.ctx, character.VoiceId.Int64)
		if err != nil {
			l.Errorf("failed to find voice id=%d: %v", character.VoiceId.Int64, err)
		} else {
			voiceType = v.Type
		}
	}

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

	// 4. 查最近消息作为 history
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

	// 6. 设置 SSE Header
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
		timeout = 300
	}
	ctx, cancel := context.WithTimeout(l.ctx, time.Duration(timeout)*time.Second)
	defer cancel()

	client := rpc.NewChatServiceClient(l.svcCtx.AiServiceConn)
	stream, err := client.ChatStream(ctx, &rpc.ChatRequest{
		SystemPrompt:       systemPrompt,
		History:            historyProto,
		UserMessage:        req.Content,
		VoiceType:          voiceType,
		Skills:             skillsProto,
		UserId:             userId,
		CurrentCharacterId: conv.CharacterId,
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
			// 如果已收到部分文本，保存已有内容并正常结束（可能只是最后一句 TTS 超时）
			if fullContent != "" {
				l.Infof("saving partial content (%d bytes) despite stream error", len(fullContent))
				break
			}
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
		case *rpc.ChatResponse_SentenceText:
			writeSSE(w, sseEvent{Type: "sentence", Content: p.SentenceText})
		case *rpc.ChatResponse_AudioChunk:
			encoded := base64.StdEncoding.EncodeToString(p.AudioChunk)
			writeSSE(w, sseEvent{Type: "audio", Content: encoded})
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
