package auth

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/auth"
	"ai-chat/internal/svc"
)

func ProfileHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		l := auth.NewProfileLogic(r.Context(), svcCtx)
		resp, err := l.Profile()
		response.Write(w, resp, err)
	}
}
