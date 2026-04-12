package conversation

import (
	"context"
	"database/sql"
	"time"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	convModel "ai-chat/model/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type CreateConversationLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewCreateConversationLogic(ctx context.Context, svcCtx *svc.ServiceContext) *CreateConversationLogic {
	return &CreateConversationLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *CreateConversationLogic) CreateConversation(req *types.CreateConversationRequest) (resp *types.CreateConversationResponse, err error) {
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	// 校验角色是否存在
	_, err = l.svcCtx.CharactersModel.FindOne(l.ctx, req.CharacterId)
	if err != nil {
		if err == sql.ErrNoRows {
			return nil, errors.ErrCharacterNotFound
		}
		l.Errorf("failed to find character: %v", err)
		return nil, err
	}

	// 创建会话
	result, err := l.svcCtx.ConversationsModel.Insert(l.ctx, &convModel.Conversations{
		UserId:      userId,
		CharacterId: req.CharacterId,
		Title:       "",
	})
	if err != nil {
		l.Errorf("failed to create conversation: %v", err)
		return nil, err
	}

	id, _ := result.LastInsertId()

	// 查询完整记录获取 CreatedAt
	conv, err := l.svcCtx.ConversationsModel.FindOne(l.ctx, id)
	if err != nil {
		l.Errorf("failed to find created conversation: %v", err)
		return nil, err
	}

	return &types.CreateConversationResponse{
		Id:          conv.Id,
		CharacterId: conv.CharacterId,
		Title:       conv.Title,
		CreatedAt:   conv.CreatedAt.Format(time.RFC3339),
	}, nil
}
