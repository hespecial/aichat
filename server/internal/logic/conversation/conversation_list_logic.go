package conversation

import (
	"context"
	"time"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type ConversationListLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewConversationListLogic(ctx context.Context, svcCtx *svc.ServiceContext) *ConversationListLogic {
	return &ConversationListLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *ConversationListLogic) ConversationList() (resp *types.ConversationListResponse, err error) {
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	conversations, err := l.svcCtx.ConversationsModel.FindAll(l.ctx, userId)
	if err != nil {
		l.Errorf("failed to find conversations: %v", err)
		return nil, err
	}

	items := make([]types.ConversationItem, 0, len(conversations))
	for _, conv := range conversations {
		// 获取角色信息（go-zero 缓存）
		char, err := l.svcCtx.CharactersModel.FindOne(l.ctx, conv.CharacterId)
		if err != nil {
			l.Errorf("failed to find character %d: %v", conv.CharacterId, err)
			continue
		}

		// 获取最近一条消息
		var lastMsg string
		var lastMsgTime string
		msg, err := l.svcCtx.MessagesModel.FindLastByConversationId(l.ctx, conv.Id)
		if err == nil && msg != nil {
			lastMsg = msg.Content
			lastMsgTime = msg.CreatedAt.Format(time.RFC3339)
		}

		items = append(items, types.ConversationItem{
			Id:              conv.Id,
			CharacterId:     conv.CharacterId,
			CharacterName:   char.Name,
			CharacterAvatar: char.Avatar,
			Title:           conv.Title,
			LastMessage:     lastMsg,
			LastMessageTime: lastMsgTime,
			CreatedAt:       conv.CreatedAt.Format(time.RFC3339),
		})
	}

	return &types.ConversationListResponse{Conversations: items}, nil
}
