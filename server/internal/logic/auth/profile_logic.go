package auth

import (
	"context"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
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
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	u, err := l.svcCtx.UsersModel.FindOne(l.ctx, userId)
	if err != nil {
		l.Errorf("failed to find user: %v", err)
		return nil, errors.ErrUserNotFound
	}

	return &types.ProfileResponse{
		Id:       u.Id,
		Username: u.Username,
		Avatar:   u.Avatar,
	}, nil
}
