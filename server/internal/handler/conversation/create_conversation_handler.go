package conversation

import (
	"net/http"

	"ai-chat/common/errors"
	"ai-chat/common/response"
	"ai-chat/common/validator"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func CreateConversationHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.CreateConversationRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}
		if err := validator.Validate(&req); err != nil {
			response.Write(w, nil, errors.New(errors.CodeParamError, err.Error()))
			return
		}

		l := conversation.NewCreateConversationLogic(r.Context(), svcCtx)
		resp, err := l.CreateConversation(&req)
		response.Write(w, resp, err)
	}
}
