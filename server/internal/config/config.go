// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package config

import "github.com/zeromicro/go-zero/rest"

type Config struct {
	rest.RestConf

	Database struct {
		Host     string
		User     string
		Password string
		DBName   string
	}

	Redis struct {
		Host string
		Type string
	}

	Auth struct {
		AccessSecret string
		AccessExpire int64
	}
}
