// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package conversation

import (
	"net/http"

	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"github.com/zeromicro/go-zero/rest/httpx"
)

// 获取会话列表
func ConversationListHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		l := conversation.NewConversationListLogic(r.Context(), svcCtx)
		resp, err := l.ConversationList()
		if err != nil {
			httpx.ErrorCtx(r.Context(), w, err)
		} else {
			httpx.OkJsonCtx(r.Context(), w, resp)
		}
	}
}
