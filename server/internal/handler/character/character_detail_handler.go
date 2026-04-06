// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package character

import (
	"net/http"

	"ai-chat/internal/logic/character"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

// 获取角色详情
func CharacterDetailHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.CharacterDetailRequest
		if err := httpx.ParsePath(r, &req); err != nil {
			httpx.ErrorCtx(r.Context(), w, err)
			return
		}

		l := character.NewCharacterDetailLogic(r.Context(), svcCtx)
		resp, err := l.CharacterDetail(&req)
		if err != nil {
			httpx.ErrorCtx(r.Context(), w, err)
		} else {
			httpx.OkJsonCtx(r.Context(), w, resp)
		}
	}
}
