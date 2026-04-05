// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package auth

import (
	"context"
	"encoding/json"
	"strconv"

	"ai-chat/common/errors"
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
	// 1. 从 context 中获取用户ID (go-zero JWT中间件会将userId存入context)
	userId, err := l.getUserIdFromContext()
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	// 2. 查询用户信息
	u, err := l.svcCtx.UsersModel.FindOne(l.ctx, userId)
	if err != nil {
		l.Errorf("failed to find user: %v", err)
		return nil, errors.ErrUserNotFound
	}

	return &types.ProfileResponse{
		Id:       u.Id,
		Username: u.Username,
		Nickname: u.Nickname,
		Avatar:   u.Avatar,
	}, nil
}

// getUserIdFromContext extracts userId from JWT context
// go-zero JWT middleware stores the payload in context
func (l *ProfileLogic) getUserIdFromContext() (int64, error) {
	// go-zero stores JWT claims as json.Number in context with key from payload
	val := l.ctx.Value("userId")
	if val == nil {
		return 0, errors.ErrTokenInvalid
	}

	switch v := val.(type) {
	case int64:
		return v, nil
	case float64:
		return int64(v), nil
	case json.Number:
		return v.Int64()
	case string:
		return strconv.ParseInt(v, 10, 64)
	}

	return 0, errors.ErrTokenInvalid
}
