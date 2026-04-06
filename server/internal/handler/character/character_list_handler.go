// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package character

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/character"
	"ai-chat/internal/svc"
)

// 获取角色列表
func CharacterListHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		l := character.NewCharacterListLogic(r.Context(), svcCtx)
		resp, err := l.CharacterList()
		response.Write(w, resp, err)
	}
}
