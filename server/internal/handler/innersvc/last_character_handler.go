// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package innersvc

import (
	"net/http"

	"ai-chat/internal/logic/innersvc"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	"github.com/zeromicro/go-zero/rest/httpx"
)

// 查询用户上一个交谈的角色
func LastCharacterHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.LastCharacterRequest
		if err := httpx.Parse(r, &req); err != nil {
			httpx.ErrorCtx(r.Context(), w, err)
			return
		}

		l := innersvc.NewLastCharacterLogic(r.Context(), svcCtx)
		resp, err := l.LastCharacter(&req)
		if err != nil {
			httpx.ErrorCtx(r.Context(), w, err)
		} else {
			httpx.OkJsonCtx(r.Context(), w, resp)
		}
	}
}
