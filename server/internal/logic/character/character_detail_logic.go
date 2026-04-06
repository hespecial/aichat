// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package character

import (
	"context"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type CharacterDetailLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 获取角色详情
func NewCharacterDetailLogic(ctx context.Context, svcCtx *svc.ServiceContext) *CharacterDetailLogic {
	return &CharacterDetailLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *CharacterDetailLogic) CharacterDetail() (resp *types.CharacterDetailResponse, err error) {
	// todo: add your logic here and delete this line

	return
}
