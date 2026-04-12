# Phase 3.1 - 后端会话模块实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现会话管理的四个 REST API（创建、列表、消息历史、删除），为后续 WebSocket 和 AI 服务对接提供数据基础。

**Architecture:** 遵循现有 Go-Zero 分层模式——goctl 生成 scaffold，手动定制 handler 和 logic。Model 层用 goctl 从 DDL 生成后扩展自定义方法。新增 `getUserIdFromContext` 公共工具方法替代 logic 中的重复代码。

**Tech Stack:** Go 1.25, Go-Zero 1.5, goctl 1.10.1, MySQL 8.0, Redis 7

---

## 文件清单

**新建文件：**
| 文件 | 职责 |
|------|------|
| `server/common/utils/context.go` | getUserIdFromContext 公共方法 |
| `server/model/conversation/conversations_model.go` | 会话模型自定义方法 |
| `server/model/conversation/conversations_model_gen.go` | goctl 生成（不修改） |
| `server/model/conversation/vars.go` | goctl 生成（不修改） |
| `server/model/message/messages_model.go` | 消息模型自定义方法 |
| `server/model/message/messages_model_gen.go` | goctl 生成（不修改） |
| `server/model/message/vars.go` | goctl 生成（不修改） |
| `server/internal/handler/conversation/create_conversation_handler.go` | 创建会话 handler |
| `server/internal/handler/conversation/conversation_list_handler.go` | 会话列表 handler |
| `server/internal/handler/conversation/message_history_handler.go` | 消息历史 handler |
| `server/internal/handler/conversation/delete_conversation_handler.go` | 删除会话 handler |
| `server/internal/logic/conversation/create_conversation_logic.go` | 创建会话 logic |
| `server/internal/logic/conversation/conversation_list_logic.go` | 会话列表 logic |
| `server/internal/logic/conversation/message_history_logic.go` | 消息历史 logic |
| `server/internal/logic/conversation/delete_conversation_logic.go` | 删除会话 logic |

**修改文件：**
| 文件 | 变更 |
|------|------|
| `server/common/errors/errors.go` | 新增 3001、3002 错误码 |
| `server/common/utils/context.go` | 新建 getUserIdFromContext |
| `server/internal/logic/auth/profile_logic.go` | 重构使用公共工具方法 |
| `server/internal/svc/service_context.go` | 新增 ConversationsModel、MessagesModel |
| `server/api/aichat.api` | 新增 Conversation 类型定义和路由 |
| `server/internal/types/types.go` | goctl 重新生成 |
| `server/internal/handler/routes.go` | goctl 重新生成 |

---

### Task 1: 创建数据库表 + 新增错误码

**Files:**
- Modify: `server/common/errors/errors.go`

- [ ] **Step 1: 创建 conversations 和 messages 数据库表**

```bash
docker exec -i ai-chat-mysql mysql -uroot -p123456 ai_chat < /Users/luxiao/project/ai-chat/deploy/sql/tables/conversations.sql
docker exec -i ai-chat-mysql mysql -uroot -p123456 ai_chat < /Users/luxiao/project/ai-chat/deploy/sql/tables/messages.sql
```

验证：
```bash
docker exec ai-chat-mysql mysql -uroot -p123456 ai_chat -e "SHOW TABLES;"
```

预期输出包含 `conversations` 和 `messages`。

- [ ] **Step 2: 在 errors.go 中新增会话模块错误码**

在 `server/common/errors/errors.go` 的 `const` 块中，在 `CodeCharacterNotFound` 之后添加：

```go
CodeConversationNotFound Code = 3001
CodeConversationForbidden Code = 3002
```

在 `var` 块中，在 `ErrCharacterNotFound` 之后添加：

```go
ErrConversationNotFound  = New(CodeConversationNotFound, "会话不存在")
ErrConversationForbidden = New(CodeConversationForbidden, "无权访问该会话")
```

在 `HTTPStatus` 函数的 `switch` 中，在 `case CodeUserNotFound, CodeCharacterNotFound:` 之后添加：

```go
case CodeConversationNotFound:
    return http.StatusNotFound
case CodeConversationForbidden:
    return http.StatusForbidden
```

- [ ] **Step 3: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

预期：无错误输出。

- [ ] **Step 4: Commit**

```bash
git add server/common/errors/errors.go
git commit -m "feat(server): add conversation error codes (3001, 3002)"
```

---

### Task 2: 生成 Model 文件 + 添加自定义方法

**Files:**
- Create: `server/model/conversation/conversations_model.go`
- Create: `server/model/message/messages_model.go`

- [ ] **Step 1: 用 goctl 生成 conversations model**

```bash
cd /Users/luxiao/project/ai-chat/server && goctl model mysql ddl -src ../deploy/sql/tables/conversations.sql -dir model/conversation --style go_zero -cache
```

- [ ] **Step 2: 用 goctl 生成 messages model**

```bash
cd /Users/luxiao/project/ai-chat/server && goctl model mysql ddl -src ../deploy/sql/tables/messages.sql -dir model/message --style go_zero -cache
```

- [ ] **Step 3: 编写 conversations_model.go 自定义方法**

将 `server/model/conversation/conversations_model.go` 内容替换为：

```go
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
```

- [ ] **Step 4: 编写 messages_model.go 自定义方法**

将 `server/model/message/messages_model.go` 内容替换为：

```go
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
```

- [ ] **Step 5: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 6: Commit**

```bash
git add server/model/conversation/ server/model/message/
git commit -m "feat(server): generate conversation and message models with custom methods"
```

---

### Task 3: 公共工具方法 + ServiceContext 注册

**Files:**
- Create: `server/common/utils/context.go`
- Modify: `server/internal/logic/auth/profile_logic.go`
- Modify: `server/internal/svc/service_context.go`

- [ ] **Step 1: 创建 getUserIdFromContext 工具方法**

新建 `server/common/utils/context.go`：

```go
package utils

import (
	"context"
	"encoding/json"
	"strconv"

	"ai-chat/common/errors"
)

// GetUserIdFromContext extracts userId from JWT context.
// go-zero JWT middleware stores the claim value in context under the key from the token payload.
func GetUserIdFromContext(ctx context.Context) (int64, error) {
	val := ctx.Value("userId")
	if val == nil {
		return 0, errors.ErrTokenInvalid
	}

	switch v := val.(type) {
	case int64:
		return v, nil
	case float64:
		return int64(v), nil
	case json.Number:
		return v.Int64()
	case string:
		return strconv.ParseInt(v, 10, 64)
	}

	return 0, errors.ErrTokenInvalid
}
```

- [ ] **Step 2: 重构 profile_logic.go 使用公共方法**

将 `server/internal/logic/auth/profile_logic.go` 替换为：

```go
package auth

import (
	"context"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type ProfileLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 获取用户信息
func NewProfileLogic(ctx context.Context, svcCtx *svc.ServiceContext) *ProfileLogic {
	return &ProfileLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *ProfileLogic) Profile() (resp *types.ProfileResponse, err error) {
	userId, err := utils.GetUserIdFromContext(l.ctx)
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	u, err := l.svcCtx.UsersModel.FindOne(l.ctx, userId)
	if err != nil {
		l.Errorf("failed to find user: %v", err)
		return nil, errors.ErrUserNotFound
	}

	return &types.ProfileResponse{
		Id:       u.Id,
		Username: u.Username,
		Avatar:   u.Avatar,
	}, nil
}
```

- [ ] **Step 3: 在 ServiceContext 中注册新模型**

将 `server/internal/svc/service_context.go` 替换为：

```go
package svc

import (
	"ai-chat/internal/config"
	"ai-chat/model/character"
	"ai-chat/model/conversation"
	"ai-chat/model/message"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

type ServiceContext struct {
	Config             config.Config
	UsersModel         user.UsersModel
	CharactersModel    character.CharactersModel
	ConversationsModel conversation.ConversationsModel
	MessagesModel      message.MessagesModel
}

func NewServiceContext(c config.Config) *ServiceContext {
	conn := sqlx.NewMysql(c.DataSource)
	return &ServiceContext{
		Config:             c,
		UsersModel:         user.NewUsersModel(conn, c.Cache),
		CharactersModel:    character.NewCharactersModel(conn, c.Cache),
		ConversationsModel: conversation.NewConversationsModel(conn, c.Cache),
		MessagesModel:      message.NewMessagesModel(conn, c.Cache),
	}
}
```

- [ ] **Step 4: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 5: Commit**

```bash
git add server/common/utils/context.go server/internal/logic/auth/profile_logic.go server/internal/svc/service_context.go
git commit -m "refactor(server): extract getUserIdFromContext, wire conversation/message models"
```

---

### Task 4: API 定义 + 代码生成

**Files:**
- Modify: `server/api/aichat.api`
- Regenerate: `server/internal/types/types.go`
- Regeneration: `server/internal/handler/routes.go`
- Create: `server/internal/handler/conversation/*.go`（goctl 生成）
- Create: `server/internal/logic/conversation/*.go`（goctl 生成）

- [ ] **Step 1: 在 aichat.api 末尾添加 Conversation 模块定义**

在 `server/api/aichat.api` 文件末尾追加以下内容：

```api

// ==================== Conversation 模块类型定义 ====================
type (
	// 创建会话请求
	CreateConversationRequest {
		CharacterId int64 `json:"characterId" validate:"required"`
	}
	// 创建会话响应
	CreateConversationResponse {
		Id          int64  `json:"id"`
		CharacterId int64  `json:"characterId"`
		Title       string `json:"title"`
		CreatedAt   string `json:"createdAt"`
	}
	// 会话列表项
	ConversationItem {
		Id              int64  `json:"id"`
		CharacterId     int64  `json:"characterId"`
		CharacterName   string `json:"characterName"`
		CharacterAvatar string `json:"characterAvatar"`
		Title           string `json:"title"`
		LastMessage     string `json:"lastMessage"`
		LastMessageTime string `json:"lastMessageTime"`
		CreatedAt       string `json:"createdAt"`
	}
	// 会话列表响应
	ConversationListResponse {
		Conversations []ConversationItem `json:"conversations"`
	}
	// 消息历史请求
	MessageHistoryRequest {
		Id       int64 `path:"id"`
		Limit    int   `form:"limit"`
		BeforeId int64 `form:"beforeId"`
	}
	// 消息项
	MessageItem {
		Id        int64  `json:"id"`
		Role      string `json:"role"`
		Content   string `json:"content"`
		CreatedAt string `json:"createdAt"`
	}
	// 消息历史响应
	MessageHistoryResponse {
		Messages []MessageItem `json:"messages"`
		HasMore  bool          `json:"hasMore"`
	}
	// 删除会话请求
	DeleteConversationRequest {
		Id int64 `path:"id"`
	}
)

// ==================== Conversation 路由定义 ====================
// 需要认证的接口
@server (
	prefix: /api/v1
	jwt:    Auth
	group:  conversation
)
service aichat {
	@doc "创建会话"
	@handler CreateConversationHandler
	post /conversations (CreateConversationRequest) returns (CreateConversationResponse)

	@doc "获取会话列表"
	@handler ConversationListHandler
	get /conversations returns (ConversationListResponse)

	@doc "获取消息历史"
	@handler MessageHistoryHandler
	get /conversations/:id/messages (MessageHistoryRequest) returns (MessageHistoryResponse)

	@doc "删除会话"
	@handler DeleteConversationHandler
	delete /conversations/:id (DeleteConversationRequest)
}
```

- [ ] **Step 2: 运行 goctl 生成代码**

```bash
cd /Users/luxiao/project/ai-chat/server && goctl api go -api api/aichat.api -dir . --style go_zero
```

预期：生成 `handler/conversation/` 和 `logic/conversation/` 下的文件，更新 `types/types.go` 和 `handler/routes.go`。

- [ ] **Step 3: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 4: Commit scaffold**

```bash
git add server/api/aichat.api server/internal/types/types.go server/internal/handler/routes.go server/internal/handler/conversation/ server/internal/logic/conversation/
git commit -m "feat(server): add conversation API definition and generated scaffold"
```

---

### Task 5: 实现 CreateConversation

**Files:**
- Modify: `server/internal/handler/conversation/create_conversation_handler.go`
- Modify: `server/internal/logic/conversation/create_conversation_logic.go`

- [ ] **Step 1: 定制 handler**

将 `server/internal/handler/conversation/create_conversation_handler.go` 替换为：

```go
package conversation

import (
	"net/http"

	"ai-chat/common/errors"
	"ai-chat/common/response"
	"ai-chat/common/validator"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func CreateConversationHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.CreateConversationRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}
		if err := validator.Validate(&req); err != nil {
			response.Write(w, nil, errors.New(errors.CodeParamError, err.Error()))
			return
		}

		l := conversation.NewCreateConversationLogic(r.Context(), svcCtx)
		resp, err := l.CreateConversation(&req)
		response.Write(w, resp, err)
	}
}
```

- [ ] **Step 2: 实现 logic**

将 `server/internal/logic/conversation/create_conversation_logic.go` 替换为：

```go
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
```

- [ ] **Step 3: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 4: Commit**

```bash
git add server/internal/handler/conversation/create_conversation_handler.go server/internal/logic/conversation/create_conversation_logic.go
git commit -m "feat(server): implement create conversation logic"
```

---

### Task 6: 实现 ConversationList

**Files:**
- Modify: `server/internal/handler/conversation/conversation_list_handler.go`
- Modify: `server/internal/logic/conversation/conversation_list_logic.go`

- [ ] **Step 1: 定制 handler**

将 `server/internal/handler/conversation/conversation_list_handler.go` 替换为：

```go
package conversation

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func ConversationListHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		l := conversation.NewConversationListLogic(r.Context(), svcCtx)
		resp, err := l.ConversationList()
		response.Write(w, resp, err)
	}
}
```

注意：goctl 可能会在 import 中包含 `httpx` 但未使用。如果编译报错，移除未使用的 import。如果 goctl 生成的代码未 import `httpx`，也无需添加。

- [ ] **Step 2: 实现 logic**

将 `server/internal/logic/conversation/conversation_list_logic.go` 替换为：

```go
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
```

- [ ] **Step 3: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 4: Commit**

```bash
git add server/internal/handler/conversation/conversation_list_handler.go server/internal/logic/conversation/conversation_list_logic.go
git commit -m "feat(server): implement conversation list logic"
```

---

### Task 7: 实现 MessageHistory

**Files:**
- Modify: `server/internal/handler/conversation/message_history_handler.go`
- Modify: `server/internal/logic/conversation/message_history_logic.go`

- [ ] **Step 1: 定制 handler**

将 `server/internal/handler/conversation/message_history_handler.go` 替换为：

```go
package conversation

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func MessageHistoryHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.MessageHistoryRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		l := conversation.NewMessageHistoryLogic(r.Context(), svcCtx)
		resp, err := l.MessageHistory(&req)
		response.Write(w, resp, err)
	}
}
```

注意：此处使用 `httpx.Parse`（而非 `ParsePath`），因为请求同时包含路径参数 `id` 和查询参数 `limit`/`beforeId`。

- [ ] **Step 2: 实现 logic**

将 `server/internal/logic/conversation/message_history_logic.go` 替换为：

```go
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
```

- [ ] **Step 3: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 4: Commit**

```bash
git add server/internal/handler/conversation/message_history_handler.go server/internal/logic/conversation/message_history_logic.go
git commit -m "feat(server): implement message history with cursor pagination"
```

---

### Task 8: 实现 DeleteConversation

**Files:**
- Modify: `server/internal/handler/conversation/delete_conversation_handler.go`
- Modify: `server/internal/logic/conversation/delete_conversation_logic.go`

- [ ] **Step 1: 定制 handler**

将 `server/internal/handler/conversation/delete_conversation_handler.go` 替换为：

```go
package conversation

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/conversation"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func DeleteConversationHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.DeleteConversationRequest
		if err := httpx.ParsePath(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		l := conversation.NewDeleteConversationLogic(r.Context(), svcCtx)
		err := l.DeleteConversation(&req)
		response.Write(w, nil, err)
	}
}
```

- [ ] **Step 2: 实现 logic**

将 `server/internal/logic/conversation/delete_conversation_logic.go` 替换为：

```go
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
```

- [ ] **Step 3: 验证编译通过**

```bash
cd /Users/luxiao/project/ai-chat/server && go build ./...
```

- [ ] **Step 4: Commit**

```bash
git add server/internal/handler/conversation/delete_conversation_handler.go server/internal/logic/conversation/delete_conversation_logic.go
git commit -m "feat(server): implement delete conversation logic"
```

---

### Task 9: 集成测试

**前置条件：** MySQL 和 Redis 已运行，server 已编译通过。

- [ ] **Step 1: 启动 server**

```bash
cd /Users/luxiao/project/ai-chat/server && go run aichat.go -f etc/aichat.yaml
```

- [ ] **Step 2: 获取 JWT Token**

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"test123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['token'])")
echo "Token: $TOKEN"
```

- [ ] **Step 3: 测试创建会话**

```bash
curl -s -X POST http://localhost:8000/api/v1/conversations \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"characterId":1}' | python3 -m json.tool
```

预期：返回 `{"code": 0, "message": "success", "data": {"id": 1, "characterId": 1, "title": "", "createdAt": "..."}}`

- [ ] **Step 4: 测试获取会话列表**

```bash
curl -s http://localhost:8000/api/v1/conversations \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

预期：返回包含刚创建的会话，含角色名称、头像等信息。

- [ ] **Step 5: 测试获取消息历史**

```bash
curl -s "http://localhost:8000/api/v1/conversations/1/messages?limit=20&beforeId=0" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

预期：返回 `{"code": 0, "data": {"messages": [], "hasMore": false}}`

- [ ] **Step 6: 测试删除会话**

```bash
curl -s -X DELETE http://localhost:8000/api/v1/conversations/1 \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

预期：返回 `{"code": 0, "message": "success"}`

- [ ] **Step 7: 验证删除后再获取返回 404**

```bash
curl -s "http://localhost:8000/api/v1/conversations/1/messages?limit=20" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

预期：返回 `{"code": 3001, "message": "会话不存在"}`

- [ ] **Step 8: 测试无 Token 访问**

```bash
curl -s http://localhost:8000/api/v1/conversations | python3 -m json.tool
```

预期：返回 HTTP 401。

---

## 自检清单

- [x] **Spec 覆盖**：创建会话（Task 5）、会话列表（Task 6）、消息历史（Task 7）、删除会话（Task 8）— 全部覆盖
- [x] **占位符扫描**：无 TBD、TODO、"implement later" 等
- [x] **类型一致性**：`ConversationItem`、`MessageItem` 等类型在 handler 和 logic 中引用一致；model import 使用 `convModel` 别名避免与 logic 包名冲突
