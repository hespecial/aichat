package voice

import (
	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

var _ VoiceModel = (*customVoiceModel)(nil)

type (
	// VoiceModel is an interface to be customized, add more methods here,
	// and implement the added methods in customVoiceModel.
	VoiceModel interface {
		voiceModel
	}

	customVoiceModel struct {
		*defaultVoiceModel
	}
)

// NewVoiceModel returns a model for the database table.
func NewVoiceModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) VoiceModel {
	return &customVoiceModel{
		defaultVoiceModel: newVoiceModel(conn, c, opts...),
	}
}
