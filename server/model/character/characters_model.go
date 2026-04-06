package character

import (
	"context"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

var _ CharactersModel = (*customCharactersModel)(nil)

type (
	// CharactersModel is an interface to be customized, add more methods here,
	// and implement the added methods in customCharactersModel.
	CharactersModel interface {
		charactersModel
		// FindAll returns all characters
		FindAll(ctx context.Context) ([]*Characters, error)
	}

	customCharactersModel struct {
		*defaultCharactersModel
	}
)

// NewCharactersModel returns a model for the database table.
func NewCharactersModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) CharactersModel {
	return &customCharactersModel{
		defaultCharactersModel: newCharactersModel(conn, c, opts...),
	}
}

// FindAll returns all characters
func (m *customCharactersModel) FindAll(ctx context.Context) ([]*Characters, error) {
	query := `SELECT id, name, description, greeting, avatar, system_prompt, skills, voice_id, created_at, updated_at FROM characters ORDER BY id`
	var characters []*Characters
	err := m.QueryRowsNoCacheCtx(ctx, &characters, query)
	if err != nil {
		return nil, err
	}
	return characters, nil
}
