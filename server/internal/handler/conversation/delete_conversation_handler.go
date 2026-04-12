package conversation

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func DeleteConversationHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.DeleteConversationRequest
		if err := httpx.ParsePath(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		l := conversation.NewDeleteConversationLogic(r.Context(), svcCtx)
		err := l.DeleteConversation(&req)
		response.Write(w, nil, err)
	}
}
