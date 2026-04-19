// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package innersvc

import (
	"context"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type LastCharacterLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 查询用户上一个交谈的角色
func NewLastCharacterLogic(ctx context.Context, svcCtx *svc.ServiceContext) *LastCharacterLogic {
	return &LastCharacterLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *LastCharacterLogic) LastCharacter(req *types.LastCharacterRequest) (resp *types.LastCharacterResponse, err error) {
	characterId, err := l.svcCtx.ConversationsModel.FindLastCharacter(l.ctx, req.UserId, req.ExcludeCharacterId)
	if err != nil {
		l.Errorf("failed to find last character for user %d: %v", req.UserId, err)
		return nil, err
	}

	char, err := l.svcCtx.CharactersModel.FindOne(l.ctx, characterId)
	if err != nil {
		l.Errorf("failed to find character %d: %v", characterId, err)
		return nil, err
	}

	return &types.LastCharacterResponse{
		CharacterId:   char.Id,
		CharacterName: char.Name,
	}, nil
}
