# Server 后端子工程指南

> 本文件为 Claude Code 提供后端子工程的上下文。

## 技术栈

| 技术 | 版本 | 说明 |
|------|------|------|
| Go | 1.21+ | 编程语言 |
| Go-Zero | 1.5.x | 微服务框架 |
| MySQL | 8.0 | 数据库 |
| Redis | 7.x | 缓存 |

## 目录结构

```
server/
├── api/                     # API 定义文件
│   └── aichat.api           # 统一 API 定义（auth + character + chat）
├── common/                  # 公共组件
│   ├── errors/              # 统一错误码（含 AI 服务错误码 5001/5002）
│   │   └── errors.go
│   ├── response/            # 统一响应格式
│   │   └── response.go
│   ├── utils/               # 工具函数
│   │   ├── context.go       # GetUserIdFromContext（从 JWT 获取 userId）
│   │   ├── jwt.go           # JWT Token 生成
│   │   └── password.go      # bcrypt 密码工具
│   └── validator/           # 参数校验器
│       └── validator.go
├── etc/                     # 配置文件
│   └── aichat.yaml
├── internal/
│   ├── config/              # 配置结构（含 AiService.Timeout）
│   ├── handler/             # 请求处理器
│   │   ├── auth/            # 认证相关
│   │   ├── character/       # 角色相关
│   │   ├── conversation/    # 会话相关
│   │   ├── chat/            # SSE 流式聊天
│   │   │   └── chat_stream_handler.go
│   │   └── innersvc/        # 内部服务（跨角色联动查询）
│   │       └── last_character_handler.go
│   ├── logic/               # 业务逻辑
│   │   ├── auth/
│   │   ├── character/
│   │   ├── conversation/
│   │   └── chat/
│   │       └── chat_stream_logic.go  # SSE + gRPC 流式编排
│   ├── svc/                 # 服务上下文（含 gRPC 连接 AiServiceConn）
│   └── types/               # 类型定义
├── model/                   # 数据模型层（按业务模块组织）
│   ├── user/                # 用户模块
│   │   ├── users_model.go       # 自定义方法
│   │   ├── users_model_gen.go   # goctl 生成（不修改）
│   │   └── vars.go              # 错误变量
│   ├── character/           # 角色模块
│   │   ├── characters_model.go      # 自定义方法（含 FindAll）
│   │   ├── characters_model_gen.go  # goctl 生成（不修改）
│   │   └── vars.go                  # 错误变量
│   ├── conversation/        # 会话模块
│   │   ├── conversations_model.go   # 自定义方法（含 FindAll）
│   │   ├── conversations_model_gen.go
│   │   └── vars.go
│   ├── message/             # 消息模块
│   │   ├── messages_model.go        # 自定义方法（含 FindRecentByConversationId）
│   │   ├── messages_model_gen.go
│   │   └── vars.go
│   └── voice/               # 音色模块（待创建）
├── rpc/                     # gRPC 生成代码
│   ├── chat_service.pb.go
│   └── chat_service_grpc.pb.go
├── assets/                  # 静态资源
│   └── avatars/             # 角色头像
├── scripts/                 # 开发脚本
│   └── test_api.sh          # API 测试脚本
└── aichat.go                # 入口文件
```

## Model 层规范

### 代码生成

```bash
# 从 DDL 生成 model
goctl model mysql ddl -src schema/users.sql -dir model/user --style go_zero -cache
```

### 文件说明

| 文件 | 说明 | 是否可编辑 |
|------|------|-----------|
| `*_model_gen.go` | goctl 生成的 CRUD | ❌ 不修改 |
| `*_model.go` | 自定义扩展方法 | ✅ 可编辑 |
| `vars.go` | 公共错误变量 | ✅ 可编辑 |

### 包命名规则

每个子目录是独立的 Go 包，包名与目录名一致：
- `model/user/` → `package user`
- 导入使用：`import "ai-chat/model/user"`，调用 `user.UsersModel`

### 扩展自定义方法

```go
// model/user/users_model.go
type UsersModel interface {
    usersModel
    // 自定义方法
    FindByEmail(ctx context.Context, email string) (*Users, error)
}

func (m *customUsersModel) FindByEmail(ctx context.Context, email string) (*Users, error) {
    query := `SELECT * FROM users WHERE email = ? LIMIT 1`
    var user Users
    err := m.QueryRowNoCacheCtx(ctx, &user, query, email)
    return &user, err
}
```

## 编码规范

### 命名约定

| 类型 | 规范 | 示例 |
|------|------|------|
| 包名 | 小写单词 | `handler`, `logic` |
| 文件名 | 小写+下划线 | `chat_ws.go` |
| 结构体 | PascalCase | `ChatService` |
| 函数（导出） | PascalCase | `SendMessage` |
| 函数（私有） | camelCase | `parseToken` |

### 错误处理

使用统一错误码定义：

```go
var (
    ErrUserNotFound   = errors.New(1001, "用户不存在")
    ErrInvalidToken   = errors.New(1002, "无效的Token")
)
```

## 当前模块进展

| 模块 | 状态 | 说明 |
|------|------|------|
| auth | ✅ 完成 | 注册/登录/用户信息 |
| character | ✅ 完成 | 角色列表/角色详情/静态头像 |
| voice | ✅ 完成 | Voice Model（goctl 生成，FindOne + FindOneByType） |
| conversation | ✅ 完成 | 会话创建/列表/消息历史/删除 |
| chat (SSE) | ✅ 完成 | SSE 流式聊天 + gRPC 调用 AI 服务 + TTS 语音集成 |
| innersvc | ✅ 完成 | 内部服务（跨角色联动：查询用户上一个交谈角色） |

### 数据库表

| 表名 | 状态 | 说明 |
|------|------|------|
| users | ✅ 已创建 | 用户表 |
| characters | ✅ 已创建 | 角色表（含 voice_id 外键） |
| voice | ✅ 已创建 | 音色表（38条数据） |
| conversations | ✅ 已创建 | 会话表 |
| messages | ✅ 已创建 | 消息表 |

### 角色数据

| 角色 | 音色 | 技能 |
|------|------|------|
| 李白 | 古装剧教学版 | 无 |
| 林黛玉 | 温婉课件配音 | 无 |
| 诸葛亮 | 磁性课件男声 | 观星、八卦、推演 |
| 孙悟空 | 名著角色猴哥 | 无 |
| 小红帽 | 动漫樱桃丸子 | 无 |

### 已实现接口

| 接口 | 路径 | 状态 |
|------|------|------|
| 用户注册 | POST /api/v1/auth/register | ✅ 已完成 |
| 用户登录 | POST /api/v1/auth/login | ✅ 已完成 |
| 用户信息 | GET /api/v1/auth/profile | ✅ 已完成 (需JWT) |
| 角色列表 | GET /api/v1/characters | ✅ 已完成 |
| 角色详情 | GET /api/v1/characters/:id | ✅ 已完成 |
| 角色头像 | GET /static/avatars/:filename | ✅ 已完成 |
| 创建会话 | POST /api/v1/conversations | ✅ 已完成 (需JWT) |
| 会话列表 | GET /api/v1/conversations | ✅ 已完成 (需JWT) |
| 消息历史 | GET /api/v1/conversations/:id/messages | ✅ 已完成 (需JWT) |
| 删除会话 | DELETE /api/v1/conversations/:id | ✅ 已完成 (需JWT) |
| SSE 流式聊天 | POST /api/v1/conversations/:id/chat | ✅ 已完成 (需JWT, SSE流式响应) |

### API 响应格式

所有接口统一使用以下格式：

```json
{
  "code": 0,
  "message": "success",
  "data": { ... }
}
```

### 错误码定义

| 错误码 | HTTP状态 | 说明 |
|--------|----------|------|
| 0 | 200 | 成功 |
| 1001 | 400 | 参数错误 |
| 1002 | 400 | 用户名已存在 |
| 1003 | 401 | 用户名或密码错误 |
| 1004 | 401 | Token无效 |
| 1005 | 401 | Token已过期 |
| 1006 | 404 | 用户不存在 |
| 2001 | 404 | 角色不存在 |
| 3001 | 404 | 会话不存在 |
| 3002 | 403 | 无权访问该会话 |
| 1000 | 500 | 服务器内部错误 |
| 5001 | 503 | AI 服务暂时不可用 |
| 5002 | 503 | AI 服务响应异常 |

## 配置文件

`etc/aichat.yaml`:

```yaml
Name: ai-chat
Host: 0.0.0.0
Port: 8000
Timeout: 120000  # REST 超时（毫秒），SSE 流式需要较长超时
# 禁用 Go-Zero 内置 Timeout 中间件（timeoutWriter 会缓冲整个响应体，导致 SSE 事件无法实时推送）

# 数据库配置
DataSource: root:123456@tcp(localhost:3306)/ai_chat?charset=utf8mb4&parseTime=true&loc=Local

# Redis 缓存配置
Cache:
  - Host: localhost:6379
    Type: node

# JWT 认证配置
Auth:
  AccessSecret: your-jwt-secret-key-change-in-production
  AccessExpire: 604800  # 7天

# AI 服务配置（gRPC）
AiService:
  Host: localhost:50051
  Timeout: 300  # gRPC 调用超时（秒），需覆盖 LLM 流式 + 逐句 TTS 合成时间
```

## 常用命令

```bash
# 开发运行
go run aichat.go -f etc/aichat.yaml    # 启动服务

# 代码生成
goctl api go -api api/aichat.api -dir . --style go_zero   # 从统一 API 文件生成代码

# Model 生成（DDL 文件在 deploy/sql/tables/ 目录）
goctl model mysql ddl -src ../deploy/sql/tables/users.sql -dir model/user --style go_zero -cache
goctl model mysql ddl -src ../deploy/sql/tables/voice.sql -dir model/voice --style go_zero -cache
goctl model mysql ddl -src ../deploy/sql/tables/characters.sql -dir model/character --style go_zero -cache
goctl model mysql ddl -src ../deploy/sql/tables/conversations.sql -dir model/conversation --style go_zero -cache
goctl model mysql ddl -src ../deploy/sql/tables/messages.sql -dir model/message --style go_zero -cache

# 构建和测试
go mod tidy                          # 整理依赖
go build -o bin/server .             # 构建
go test ./...                        # 运行测试

# API 测试
make test-api                        # 运行 API 测试脚本
```

## 相关资源

- **zero-skills 知识库**：`.claude/skills/` - go-zero 开发完整指南
  - `references/database-patterns.md` - 数据库操作模式
  - `references/rest-api-patterns.md` - REST API 模式
  - `references/goctl-commands.md` - goctl 命令参考
- **官方文档**：https://go-zero.dev
