// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package character

import (
	"context"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type CharacterListLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 获取角色列表
func NewCharacterListLogic(ctx context.Context, svcCtx *svc.ServiceContext) *CharacterListLogic {
	return &CharacterListLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *CharacterListLogic) CharacterList() (resp *types.CharacterListResponse, err error) {
	// 查询所有角色
	characters, err := l.svcCtx.CharactersModel.FindAll(l.ctx)
	if err != nil {
		l.Errorf("failed to find all characters: %v", err)
		return nil, err
	}

	// 转换为响应格式
	briefs := make([]types.CharacterBrief, 0, len(characters))
	for _, c := range characters {
		briefs = append(briefs, types.CharacterBrief{
			Id:          c.Id,
			Name:        c.Name,
			Description: c.Description.String,
			Avatar:      c.Avatar,
		})
	}

	return &types.CharacterListResponse{
		Characters: briefs,
	}, nil
}
