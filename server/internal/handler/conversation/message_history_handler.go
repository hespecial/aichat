package conversation

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func MessageHistoryHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.MessageHistoryRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		l := conversation.NewMessageHistoryLogic(r.Context(), svcCtx)
		resp, err := l.MessageHistory(&req)
		response.Write(w, resp, err)
	}
}
