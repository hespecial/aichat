package message

import (
	"context"
	"database/sql"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

var _ MessagesModel = (*customMessagesModel)(nil)

type (
	// MessagesModel is an interface to be customized, add more methods here,
	// and implement the added methods in customMessagesModel.
	MessagesModel interface {
		messagesModel
		FindByConversationIdBeforeId(ctx context.Context, conversationId int64, beforeId int64, limit int) ([]*Messages, error)
		FindLastByConversationId(ctx context.Context, conversationId int64) (*Messages, error)
		DeleteByConversationId(ctx context.Context, conversationId int64) error
		FindRecentByConversationId(ctx context.Context, conversationId int64, limit int) ([]*Messages, error)
	}

	customMessagesModel struct {
		*defaultMessagesModel
	}
)

// NewMessagesModel returns a model for the database table.
func NewMessagesModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) MessagesModel {
	return &customMessagesModel{
		defaultMessagesModel: newMessagesModel(conn, c, opts...),
	}
}

func (m *customMessagesModel) FindByConversationIdBeforeId(ctx context.Context, conversationId int64, beforeId int64, limit int) ([]*Messages, error) {
	var query string
	var args []interface{}
	if beforeId > 0 {
		query = `SELECT id, conversation_id, role, content, skill_data, created_at FROM messages WHERE conversation_id = ? AND id < ? ORDER BY id DESC LIMIT ?`
		args = []interface{}{conversationId, beforeId, limit + 1}
	} else {
		query = `SELECT id, conversation_id, role, content, skill_data, created_at FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?`
		args = []interface{}{conversationId, limit + 1}
	}
	var messages []*Messages
	err := m.QueryRowsNoCacheCtx(ctx, &messages, query, args...)
	if err != nil {
		return nil, err
	}
	return messages, nil
}

func (m *customMessagesModel) FindLastByConversationId(ctx context.Context, conversationId int64) (*Messages, error) {
	query := `SELECT id, conversation_id, role, content, skill_data, created_at FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 1`
	var msg Messages
	err := m.QueryRowNoCacheCtx(ctx, &msg, query, conversationId)
	if err != nil {
		return nil, err
	}
	return &msg, nil
}

func (m *customMessagesModel) DeleteByConversationId(ctx context.Context, conversationId int64) error {
	query := `DELETE FROM messages WHERE conversation_id = ?`
	_, err := m.ExecCtx(ctx, func(ctx context.Context, conn sqlx.SqlConn) (sql.Result, error) {
		return conn.ExecCtx(ctx, query, conversationId)
	})
	return err
}

func (m *customMessagesModel) FindRecentByConversationId(ctx context.Context, conversationId int64, limit int) ([]*Messages, error) {
	query := `SELECT id, conversation_id, role, content, skill_data, created_at FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?`
	var messages []*Messages
	err := m.QueryRowsNoCacheCtx(ctx, &messages, query, conversationId, limit)
	if err != nil {
		return nil, err
	}
	// Reverse to chronological order (oldest first)
	for i, j := 0, len(messages)-1; i < j; i, j = i+1, j-1 {
		messages[i], messages[j] = messages[j], messages[i]
	}
	return messages, nil
}
