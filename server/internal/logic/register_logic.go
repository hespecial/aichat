// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package logic

import (
	"context"
	"database/sql"
	"errors"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	"ai-chat/model"

	"github.com/zeromicro/go-zero/core/logx"
	"golang.org/x/crypto/bcrypt"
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
	// 1. 参数校验
	if len(req.Username) < 3 || len(req.Username) > 20 {
		return nil, errors.New("用户名长度需在3-20个字符之间")
	}
	if len(req.Password) < 6 || len(req.Password) > 20 {
		return nil, errors.New("密码长度需在6-20个字符之间")
	}

	// 2. 检查用户名是否已存在
	_, err = l.svcCtx.UsersModel.FindOneByUsername(l.ctx, req.Username)
	if err == nil {
		return nil, errors.New("用户名已存在")
	}
	if !errors.Is(err, model.ErrNotFound) {
		l.Logger.Errorf("查询用户失败: %v", err)
		return nil, errors.New("系统繁忙，请稍后重试")
	}

	// 3. 加密密码
	hashedPassword, err := bcrypt.GenerateFromPassword([]byte(req.Password), bcrypt.DefaultCost)
	if err != nil {
		l.Logger.Errorf("密码加密失败: %v", err)
		return nil, errors.New("密码加密失败")
	}

	// 4. 创建用户
	nickname := req.Nickname
	if nickname == "" {
		nickname = req.Username
	}

	result, err := l.svcCtx.UsersModel.Insert(l.ctx, &model.Users{
		Username:  req.Username,
		Password:  string(hashedPassword),
		Nickname:  nickname,
		DeletedAt: sql.NullTime{Valid: false},
	})
	if err != nil {
		l.Logger.Errorf("创建用户失败: %v", err)
		return nil, errors.New("创建用户失败")
	}

	userId, _ := result.LastInsertId()

	return &types.RegisterResponse{
		UserId:   userId,
		Username: req.Username,
	}, nil
}
