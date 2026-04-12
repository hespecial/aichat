package conversation

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
)

func ConversationListHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		l := conversation.NewConversationListLogic(r.Context(), svcCtx)
		resp, err := l.ConversationList()
		response.Write(w, resp, err)
	}
}
