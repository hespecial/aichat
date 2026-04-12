package conversation

import (
	"context"
	"database/sql"
	"time"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type MessageHistoryLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewMessageHistoryLogic(ctx context.Context, svcCtx *svc.ServiceContext) *MessageHistoryLogic {
	return &MessageHistoryLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *MessageHistoryLogic) MessageHistory(req *types.MessageHistoryRequest) (resp *types.MessageHistoryResponse, err error) {
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	// 校验会话是否存在且属于当前用户
	conv, err := l.svcCtx.ConversationsModel.FindOne(l.ctx, req.Id)
	if err != nil {
		if err == sql.ErrNoRows {
			return nil, errors.ErrConversationNotFound
		}
		l.Errorf("failed to find conversation: %v", err)
		return nil, err
	}
	if conv.UserId != userId {
		return nil, errors.ErrConversationForbidden
	}

	// 参数默认值
	limit := req.Limit
	if limit <= 0 || limit > 50 {
		limit = 20
	}

	// 查询消息（多查一条判断 hasMore）
	messages, err := l.svcCtx.MessagesModel.FindByConversationIdBeforeId(l.ctx, req.Id, req.BeforeId, limit)
	if err != nil {
		l.Errorf("failed to find messages: %v", err)
		return nil, err
	}

	hasMore := len(messages) > limit
	if hasMore {
		messages = messages[:limit]
	}

	items := make([]types.MessageItem, 0, len(messages))
	for _, msg := range messages {
		items = append(items, types.MessageItem{
			Id:        msg.Id,
			Role:      msg.Role,
			Content:   msg.Content,
			CreatedAt: msg.CreatedAt.Format(time.RFC3339),
		})
	}

	return &types.MessageHistoryResponse{
		Messages: items,
		HasMore:  hasMore,
	}, nil
}
