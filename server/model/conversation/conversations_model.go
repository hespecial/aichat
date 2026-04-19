package conversation

import (
	"context"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

var _ ConversationsModel = (*customConversationsModel)(nil)

type (
	// ConversationsModel is an interface to be customized, add more methods here,
	// and implement the added methods in customConversationsModel.
	ConversationsModel interface {
		conversationsModel
		FindAll(ctx context.Context, userId int64) ([]*Conversations, error)
		FindLastCharacter(ctx context.Context, userId int64, excludeCharacterId int64) (int64, error)
	}

	customConversationsModel struct {
		*defaultConversationsModel
	}
)

// NewConversationsModel returns a model for the database table.
func NewConversationsModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) ConversationsModel {
	return &customConversationsModel{
		defaultConversationsModel: newConversationsModel(conn, c, opts...),
	}
}

func (m *customConversationsModel) FindAll(ctx context.Context, userId int64) ([]*Conversations, error) {
	query := `SELECT id, user_id, character_id, title, created_at, updated_at FROM conversations WHERE user_id = ? ORDER BY updated_at DESC`
	var conversations []*Conversations
	err := m.QueryRowsNoCacheCtx(ctx, &conversations, query, userId)
	if err != nil {
		return nil, err
	}
	return conversations, nil
}

func (m *customConversationsModel) FindLastCharacter(ctx context.Context, userId int64, excludeCharacterId int64) (int64, error) {
	var characterId int64
	query := `SELECT character_id FROM conversations WHERE user_id = ? AND character_id != ? ORDER BY updated_at DESC LIMIT 1`
	err := m.QueryRowNoCacheCtx(ctx, &characterId, query, userId, excludeCharacterId)
	if err != nil {
		return 0, err
	}
	return characterId, nil
}
