// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package svc

import (
	"fmt"

	"ai-chat/internal/config"
	"ai-chat/model"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/redis"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

type ServiceContext struct {
	Config     config.Config
	UsersModel model.UsersModel
}

func NewServiceContext(c config.Config) *ServiceContext {
	// 构建数据库连接字符串
	dsn := fmt.Sprintf("%s:%s@tcp(%s)/%s?charset=utf8mb4&parseTime=true&loc=Local",
		c.Database.User,
		c.Database.Password,
		c.Database.Host,
		c.Database.DBName,
	)
	conn := sqlx.NewMysql(dsn)

	// Redis 缓存配置
	redisCache := cache.CacheConf{
		cache.NodeConf{
			RedisConf: redis.RedisConf{
				Host: c.Redis.Host,
				Type: c.Redis.Type,
			},
		},
	}

	return &ServiceContext{
		Config:     c,
		UsersModel: model.NewUsersModel(conn, redisCache),
	}
}
