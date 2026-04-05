// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package logic

import (
	"context"
	"encoding/json"
	"errors"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type ProfileLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 获取用户信息
func NewProfileLogic(ctx context.Context, svcCtx *svc.ServiceContext) *ProfileLogic {
	return &ProfileLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *ProfileLogic) Profile() (resp *types.ProfileResponse, err error) {
	// 从上下文获取用户ID（由 go-zero JWT 中间件自动注入）
	userIdVal := l.ctx.Value("userId")
	if userIdVal == nil {
		return nil, errors.New("未登录")
	}

	// 处理不同类型的 userId
	var userId int64
	switch v := userIdVal.(type) {
	case int64:
		userId = v
	case json.Number:
		userId, err = v.Int64()
		if err != nil {
			return nil, errors.New("Token无效")
		}
	case float64:
		userId = int64(v)
	default:
		return nil, errors.New("Token无效")
	}

	// 查询用户信息
	user, err := l.svcCtx.UsersModel.FindOne(l.ctx, userId)
	if err != nil {
		return nil, errors.New("用户不存在")
	}

	return &types.ProfileResponse{
		Id:       user.Id,
		Username: user.Username,
		Nickname: user.Nickname,
		Avatar:   user.Avatar,
	}, nil
}
