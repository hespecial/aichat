# Phase 3.5 - 前端聊天 UI 设计

> 创建日期：2026-04-17
> 状态：待评审

## 概述

Phase 3.5 实现前端聊天界面，让用户可以与角色进行流式文字对话。后端 SSE 流式接口（Phase 3.4）已就绪，前端需要新建聊天页、API 模块、Store、SSE 工具及相关组件。

**设计原则：** 移动端优先的单栏布局，纯文本消息，逐字追加显示，遵循 DESIGN.md 黑白主题。

## 1. 路由与导航

### 路由表

| 路径 | 组件 | 说明 |
|------|------|------|
| `/characters` | CharacterListView（已有） | 角色大厅 |
| `/chat/:characterId` | ChatView（新建） | 聊天页 |

路由使用 `characterId` 而非 `conversationId`。进入聊天页时，前端查找或创建该角色的会话。

### 导航流程

```
角色列表页 → 点击角色卡片 → 详情弹窗
                              ↓
                     点击"开始对话"
                              ↓
              GET /conversations 查找已有会话
              或 POST /conversations 创建新会话
                              ↓
              router.push('/chat/:characterId')
                              ↓
              加载消息历史 + 渲染聊天界面
```

### 角色列表页改动

- `CharacterListView.handleStartChat`：调用查找/创建会话逻辑 → 跳转 `/chat/:characterId`
- 角色卡片按钮文字：有进行中的会话显示"继续对话"，无会话显示"开始对话"

## 2. 页面布局

移动端单栏布局，自上而下：

```
┌──────────────────────────────┐
│  ← 角色名    ⋮ (菜单)        │  顶栏
├──────────────────────────────┤
│                              │
│  [角色气泡] 你好，我是李白~  │  消息区域（可滚动）
│                              │
│       有什么想聊的？ [用户气泡]│
│                              │
│  [角色气泡] 逐字出现的文字... │  流式追加中
│                              │
├──────────────────────────────┤
│  [输入框_____________] [发送] │  底栏
└──────────────────────────────┘
```

### 顶栏

- 左侧：返回箭头（`←`），点击回角色列表
- 中间：角色名称
- 右侧：菜单按钮（`⋮`），菜单项：
  - "历史会话" → 底部弹出抽屉，显示该角色的所有会话
  - "新建会话" → 创建新会话并刷新聊天
  - "删除会话" → 确认后删除当前会话并返回角色列表

### 消息区域

- 角色消息：靠左，带角色头像小圆圈 + 白色气泡
- 用户消息：靠右，黑色气泡白字
- 流式回复时：气泡内文字逐字追加，底部显示闪烁光标动画
- 向上滚动加载更多历史消息（游标分页，每次 20 条）
- 进入页面自动滚到底部
- 收到新消息自动滚到底部（用户正在上翻看历史时不强制滚动）

### 底栏

- 单行输入框 + 发送按钮
- AI 回复期间发送按钮禁用
- Enter 发送，Shift+Enter 换行
- 输入框自动扩展高度（最多 4 行）

### 角色招呼语

进入聊天页时，如果消息历史为空，使用角色详情中的 `greeting` 字段作为首条角色消息展示。纯前端展示，不存入数据库。

### 历史会话抽屉

底部弹出，显示该角色的所有会话（标题 + 最后消息时间），当前会话高亮。点击切换会话。

## 3. 数据层

### 新增文件

```
src/
├── api/
│   ├── conversation.ts        # 会话 CRUD 接口
│   └── chat.ts                # SSE 流式聊天
├── types/
│   └── chat.ts                # 类型定义
├── stores/
│   └── chat.ts                # Pinia store
├── composables/
│   └── useSSEStream.ts        # SSE 流解析工具
├── components/
│   ├── MessageBubble.vue      # 消息气泡
│   ├── ChatInput.vue          # 输入框 + 发送
│   ├── TypingIndicator.vue    # 打字光标动画
│   └── ConversationDrawer.vue # 历史会话抽屉
└── views/
    └── chat/
        └── ChatView.vue       # 聊天页面
```

### 类型定义（types/chat.ts）

```typescript
interface Conversation {
  id: number
  characterId: number
  characterName: string
  characterAvatar: string
  title: string
  lastMessage: string
  lastMessageTime: string
  createdAt: string
}

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  createdAt: string
}

type SSEEvent =
  | { type: 'chunk'; content: string }
  | { type: 'done'; messageId: number }
  | { type: 'error'; code: number; message: string }

interface MessageHistoryResponse {
  messages: Message[]
  hasMore: boolean
}
```

### API 模块

**api/conversation.ts：**
- `createConversation(characterId: number)` → POST /api/v1/conversations
- `getConversations()` → GET /api/v1/conversations
- `getMessages(conversationId: number, limit?: number, beforeId?: number)` → GET /api/v1/conversations/:id/messages
- `deleteConversation(conversationId: number)` → DELETE /api/v1/conversations/:id

**api/chat.ts：**
- `sendChatStream(conversationId: number, content: string, callbacks: SSECallbacks)` → POST（fetch + ReadableStream）

```typescript
interface SSECallbacks {
  onChunk: (content: string) => void
  onDone: (messageId: number) => void
  onError: (code: number, message: string) => void
}
```

### SSE 工具（composables/useSSEStream.ts）

使用 `fetch` + `ReadableStream` 实现流式读取：

1. 发起 POST 请求，带 `Authorization: Bearer <token>` 和 `Content-Type: application/json`
2. 通过 `response.body.getReader()` 逐块读取
3. 按行解析 `data: {...}\n\n` 格式的 SSE 事件
4. JSON 解析后按 `type` 字段分发到对应回调
5. 支持 `AbortController` 取消进行中的请求

### Pinia Store（stores/chat.ts）

```
State:
  - currentConversation: Conversation | null
  - messages: Message[]              // 按时间正序
  - isStreaming: boolean             // AI 正在回复
  - streamingContent: string         // 流式回复累积文本
  - hasMore: boolean                 // 是否有更多历史消息
  - characterId: number | null       // 当前角色 ID

Actions:
  - loadConversation(characterId)    // 查找或创建会话
  - fetchMessages()                  // 加载消息历史
  - loadMoreMessages()               // 加载更多（向上翻页）
  - sendMessage(content)             // 发送 + 启动 SSE 流
  - switchConversation(id)           // 切换到指定会话
  - deleteConversation()             // 删除当前会话
  - reset()                          // 离开页面时清理
```

### 数据流

```
用户输入 → sendMessage(content)
  ├─ 1. 立即添加用户消息到 messages[]
  ├─ 2. 设置 isStreaming = true, streamingContent = ''
  ├─ 3. fetch POST /conversations/:id/chat
  ├─ 4. SSE onChunk → 追加 streamingContent
  ├─ 5. SSE onDone → 创建完整 assistant 消息加入 messages[], 清除 streamingContent
  └─ 6. SSE onError → 显示错误提示, 清除 streamingContent
```

## 4. 异常处理与边界情况

### 加载状态

| 场景 | 表现 |
|------|------|
| 首次进入聊天页 | 消息区域显示 loading spinner |
| 加载更多历史消息 | 消息列表顶部显示 loading，滚动位置不跳动 |
| 发送消息 | 发送按钮变为禁用状态 |
| AI 流式回复中 | 气泡逐字显示 + 闪烁光标，发送按钮禁用 |

### 错误处理

| 场景 | 处理方式 |
|------|----------|
| 网络断开 / 后端不可达 | 消息区域显示错误提示条，带"重试"按钮 |
| SSE error 事件（5001/5002） | 移除流式消息气泡，Toast 提示"AI 暂时无法回复" |
| Token 过期（401） | 跳转登录页（复用 axios 拦截器逻辑） |
| 会话不存在（3001） | 提示"会话已删除"，返回角色列表 |
| SSE 请求失败（非 200） | 解析 JSON 错误响应，Toast 提示 |

### 边界情况

- **空消息：** 输入框为空或纯空格时 disabled 发送按钮
- **长消息：** 输入框自动扩展（最多 4 行），气泡内自然换行
- **大量历史消息：** 每次加载 20 条，游标分页
- **快速切换角色/离开页面：** AbortController 取消 SSE 请求，reset() 清理 store
- **重复发送：** isStreaming 期间禁用发送按钮和 Enter 键
- **删除会话：** 确认弹窗，删除后返回角色列表
- **新建会话：** 创建后清空消息区域，显示 greeting

## 5. 后续扩展性

当前设计为 Phase 4 TTS 和 Phase 5 技能系统预留了扩展点：

- **SSE 协议扩展：** 新增 `audio` 事件类型即可支持 TTS 音频流，fetch + ReadableStream 解析器只需加一个 case 分支
- **消息类型扩展：** `Message` 接口可增加可选的 `type` 字段和 `skillData` 字段，支持技能卡片渲染
- **TTS 独立接口：** 文本流走 SSE，音频可走单独 API（`GET /messages/:id/audio`），两者解耦

## 后端依赖

以下接口已实现（Phase 3.1 + 3.4），前端直接对接：

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/v1/conversations` | POST | 创建会话 `{characterId}` |
| `/api/v1/conversations` | GET | 会话列表 |
| `/api/v1/conversations/:id/messages` | GET | 消息历史（游标分页） |
| `/api/v1/conversations/:id` | DELETE | 删除会话 |
| `/api/v1/conversations/:id/chat` | POST (SSE) | 流式聊天 `{content}` |
| `/api/v1/characters/:id` | GET | 角色详情（含 greeting） |
