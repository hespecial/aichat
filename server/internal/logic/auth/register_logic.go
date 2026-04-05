// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package auth

import (
	"context"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/logx"
)

type RegisterLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 用户注册
func NewRegisterLogic(ctx context.Context, svcCtx *svc.ServiceContext) *RegisterLogic {
	return &RegisterLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *RegisterLogic) Register(req *types.RegisterRequest) (resp *types.RegisterResponse, err error) {
	// 1. 检查用户名是否已存在
	_, err = l.svcCtx.UsersModel.FindOneByUsername(l.ctx, req.Username)
	if err == nil {
		return nil, errors.ErrUsernameExists
	}
	if err != user.ErrNotFound {
		l.Logger.Errorf("failed to check username: %v", err)
		return nil, errors.ErrInternalError
	}

	// 2. 加密密码
	hashedPassword, err := utils.HashPassword(req.Password)
	if err != nil {
		l.Logger.Errorf("failed to hash password: %v", err)
		return nil, errors.ErrInternalError
	}

	// 3. 创建用户
	nickname := req.Nickname
	if nickname == "" {
		nickname = req.Username
	}

	result, err := l.svcCtx.UsersModel.Insert(l.ctx, &user.Users{
		Username: req.Username,
		Password: hashedPassword,
		Nickname: nickname,
		Avatar:   "",
	})
	if err != nil {
		l.Logger.Errorf("failed to insert user: %v", err)
		return nil, errors.ErrInternalError
	}

	userId, _ := result.LastInsertId()

	return &types.RegisterResponse{
		UserId:   userId,
		Username: req.Username,
	}, nil
}
