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

// SSE 流式聊天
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
