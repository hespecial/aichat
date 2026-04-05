package auth

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/common/validator"
	"ai-chat/common/errors"
	"ai-chat/internal/logic/auth"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func RegisterHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.RegisterRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		// 自动校验
		if err := validator.Validate(&req); err != nil {
			response.Write(w, nil, errors.New(errors.CodeParamError, err.Error()))
			return
		}

		l := auth.NewRegisterLogic(r.Context(), svcCtx)
		resp, err := l.Register(&req)
		response.Write(w, resp, err)
	}
}
