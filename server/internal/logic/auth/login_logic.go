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

type LoginLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 用户登录
func NewLoginLogic(ctx context.Context, svcCtx *svc.ServiceContext) *LoginLogic {
	return &LoginLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *LoginLogic) Login(req *types.LoginRequest) (resp *types.LoginResponse, err error) {
	// 1. 参数校验
	if req.Username == "" || req.Password == "" {
		return nil, errors.New(errors.CodeParamError, "用户名和密码不能为空")
	}

	// 2. 查询用户
	u, err := l.svcCtx.UsersModel.FindOneByUsername(l.ctx, req.Username)
	if err != nil {
		if err == user.ErrNotFound {
			return nil, errors.ErrLoginFailed
		}
		l.Errorf("failed to find user: %v", err)
		return nil, errors.ErrInternalError
	}

	// 3. 验证密码
	if !utils.CheckPassword(req.Password, u.Password) {
		return nil, errors.ErrLoginFailed
	}

	// 4. 生成 JWT Token
	token, expireAt, err := utils.GenerateToken(
		u.Id,
		u.Username,
		l.svcCtx.Config.Auth.AccessSecret,
		l.svcCtx.Config.Auth.AccessExpire,
	)
	if err != nil {
		l.Errorf("failed to generate token: %v", err)
		return nil, errors.ErrInternalError
	}

	return &types.LoginResponse{
		Token:    token,
		ExpireAt: expireAt,
		User: types.UserInfo{
			Id:       u.Id,
			Username: u.Username,
			Nickname: u.Nickname,
			Avatar:   u.Avatar,
		},
	}, nil
}
