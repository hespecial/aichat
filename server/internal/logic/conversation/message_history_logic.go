// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package conversation

import (
	"context"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type MessageHistoryLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 获取消息历史
func NewMessageHistoryLogic(ctx context.Context, svcCtx *svc.ServiceContext) *MessageHistoryLogic {
	return &MessageHistoryLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *MessageHistoryLogic) MessageHistory(req *types.MessageHistoryRequest) (resp *types.MessageHistoryResponse, err error) {
	// todo: add your logic here and delete this line

	return
}
