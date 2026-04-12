# Phase 3.1 - 后端会话模块设计

## 概述

实现用户与角色之间的会话管理，包括创建会话、获取会话列表、查看消息历史、删除会话。为后续 WebSocket 实时通信（Phase 3.4）和 AI 服务对接（Phase 3.2）提供数据基础。

## 设计决策

| 决策项 | 选择 | 理由 |
|--------|------|------|
| 同用户+角色会话 | 允许多个 | 实现简单，无需查重 |
| 删除策略 | 硬删除 | 毕设项目，无需数据恢复 |
| 消息分页 | 游标分页（beforeId） | 适合聊天场景无限滚动 |

## API 接口设计

所有接口均需 JWT 认证。

### 创建会话

`POST /api/v1/conversations`

```json
// 请求
{ "characterId": 1 }

// 响应
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "characterId": 1,
    "title": "",
    "createdAt": "2026-04-12T10:00:00Z"
  }
}
```

### 获取会话列表

`GET /api/v1/conversations`

```json
// 响应
{
  "code": 0,
  "message": "success",
  "data": {
    "conversations": [
      {
        "id": 1,
        "characterId": 1,
        "characterName": "李白",
        "characterAvatar": "/static/avatars/libai.png",
        "title": "",
        "lastMessage": "你好啊！",
        "lastMessageTime": "2026-04-12T10:05:00Z",
        "createdAt": "2026-04-12T10:00:00Z"
      }
    ]
  }
}
```

### 获取消息历史

`GET /api/v1/conversations/:id/messages?limit=20&beforeId=0`

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| limit | int | 20 | 每页条数，范围 1~50 |
| beforeId | int64 | 0 | 加载此 ID 之前的消息，0 表示最新 |

```json
// 响应
{
  "code": 0,
  "message": "success",
  "data": {
    "messages": [
      { "id": 10, "role": "user", "content": "...", "skillData": null, "createdAt": "..." },
      { "id": 9, "role": "assistant", "content": "...", "skillData": {}, "createdAt": "..." }
    ],
    "hasMore": true
  }
}
```

消息按 `id DESC` 排序（最新的在前）。

### 删除会话

`DELETE /api/v1/conversations/:id`

```json
// 响应
{
  "code": 0,
  "message": "success"
}
```

## 数据流

### Model 层

**新增 `model/conversation/`：**
- `conversations_model_gen.go` — goctl 生成，基础 CRUD
- `conversations_model.go` — 自定义方法：
  - `FindByUserId(ctx, userId) ([]*Conversations, error)` — 查用户所有会话
  - `DeleteById(ctx, id) error` — 硬删除会话

**新增 `model/message/`：**
- `messages_model_gen.go` — goctl 生成，基础 CRUD
- `messages_model.go` — 自定义方法：
  - `FindByConversationIdBeforeId(ctx, conversationId, beforeId, limit) ([]*Messages, error)` — 游标分页
  - `FindLastByConversationId(ctx, conversationId) (*Messages, error)` — 最近一条消息
  - `DeleteByConversationId(ctx, conversationId) error` — 级联删除消息

### ServiceContext

新增字段：
```go
ConversationsModel conversation.ConversationsModel
MessagesModel      message.MessagesModel
```

### 错误码

| 错误码 | 常量 | HTTP 状态 | 说明 |
|--------|------|-----------|------|
| 3001 | CodeConversationNotFound | 404 | 会话不存在 |
| 3002 | CodeConversationForbidden | 403 | 无权访问该会话 |

## 安全与边界

- **权限校验**：所有会话操作通过 JWT 获取 userId，只能操作自己的会话
- **参数校验**：characterId 必填且校验角色存在；limit 范围 1~50；beforeId ≥ 0
- **删除**：事务内先删消息再删会话，保证数据一致性
- **空列表**：会话列表为空返回空数组，消息无更多数据返回 `hasMore: false`
