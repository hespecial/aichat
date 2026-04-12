package conversation

import (
	"context"
	"database/sql"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type DeleteConversationLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewDeleteConversationLogic(ctx context.Context, svcCtx *svc.ServiceContext) *DeleteConversationLogic {
	return &DeleteConversationLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *DeleteConversationLogic) DeleteConversation(req *types.DeleteConversationRequest) error {
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		return errors.ErrTokenInvalid
	}

	// 校验会话是否存在且属于当前用户
	conv, err := l.svcCtx.ConversationsModel.FindOne(l.ctx, req.Id)
	if err != nil {
		if err == sql.ErrNoRows {
			return errors.ErrConversationNotFound
		}
		l.Errorf("failed to find conversation: %v", err)
		return err
	}
	if conv.UserId != userId {
		return errors.ErrConversationForbidden
	}

	// 先删消息再删会话
	if err := l.svcCtx.MessagesModel.DeleteByConversationId(l.ctx, req.Id); err != nil {
		l.Errorf("failed to delete messages: %v", err)
		return err
	}

	if err := l.svcCtx.ConversationsModel.Delete(l.ctx, req.Id); err != nil {
		l.Errorf("failed to delete conversation: %v", err)
		return err
	}

	return nil
}
