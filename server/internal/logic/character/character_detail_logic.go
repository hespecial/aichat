// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package character

import (
	"context"
	"database/sql"
	"encoding/json"

	"ai-chat/common/errors"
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

func (l *CharacterDetailLogic) CharacterDetail(req *types.CharacterDetailRequest) (resp *types.CharacterDetailResponse, err error) {
	// 查询角色
	character, err := l.svcCtx.CharactersModel.FindOne(l.ctx, req.Id)
	if err != nil {
		if err == sql.ErrNoRows {
			return nil, errors.ErrCharacterNotFound
		}
		l.Errorf("failed to find character: %v", err)
		return nil, err
	}

	// 解析 skills JSON
	var skills []types.SkillInfo
	if character.Skills.Valid && len(character.Skills.String) > 0 {
		if err := json.Unmarshal([]byte(character.Skills.String), &skills); err != nil {
			l.Errorf("failed to unmarshal skills: %v", err)
			skills = []types.SkillInfo{}
		}
	} else {
		skills = []types.SkillInfo{}
	}

	return &types.CharacterDetailResponse{
		Id:          character.Id,
		Name:        character.Name,
		Description: character.Description.String,
		Avatar:      character.Avatar,
		Greeting:    character.Greeting,
		Skills:      skills,
	}, nil
}
