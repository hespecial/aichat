// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package svc

import (
	"ai-chat/internal/config"
	"ai-chat/model/character"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

type ServiceContext struct {
	Config          config.Config
	UsersModel      user.UsersModel
	CharactersModel character.CharactersModel
}

func NewServiceContext(c config.Config) *ServiceContext {
	conn := sqlx.NewMysql(c.DataSource)
	return &ServiceContext{
		Config:          c,
		UsersModel:      user.NewUsersModel(conn, c.Cache),
		CharactersModel: character.NewCharactersModel(conn, c.Cache),
	}
}
