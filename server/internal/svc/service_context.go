package svc

import (
	"fmt"

	"ai-chat/internal/config"
	"ai-chat/model/character"
	"ai-chat/model/conversation"
	"ai-chat/model/message"
	"ai-chat/model/user"
	"ai-chat/model/voice"

	"github.com/zeromicro/go-zero/core/logx"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

type ServiceContext struct {
	Config             config.Config
	UsersModel         user.UsersModel
	CharactersModel    character.CharactersModel
	ConversationsModel conversation.ConversationsModel
	MessagesModel      message.MessagesModel
	VoiceModel         voice.VoiceModel
	AiServiceConn      *grpc.ClientConn
}

func NewServiceContext(c config.Config) *ServiceContext {
	conn := sqlx.NewMysql(c.DataSource)

	aiConn, err := grpc.NewClient(
		c.AiService.Host,
		grpc.WithTransportCredentials(insecure.NewCredentials()),
	)
	if err != nil {
		logx.Must(fmt.Errorf("failed to connect AI service: %w", err))
	}

	return &ServiceContext{
		Config:             c,
		UsersModel:         user.NewUsersModel(conn, c.Cache),
		CharactersModel:    character.NewCharactersModel(conn, c.Cache),
		ConversationsModel: conversation.NewConversationsModel(conn, c.Cache),
		MessagesModel:      message.NewMessagesModel(conn, c.Cache),
		VoiceModel:         voice.NewVoiceModel(conn, c.Cache),
		AiServiceConn:      aiConn,
	}
}
