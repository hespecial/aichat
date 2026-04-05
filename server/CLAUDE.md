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
├── api/                 # API 网关层
│   ├── etc/             # 配置文件
│   ├── chat.api         # API 定义
│   └── internal/
│       ├── handler/     # 请求处理器
│       ├── logic/       # 业务逻辑
│       ├── svc/         # 服务上下文
│       └── types/       # 类型定义
├── model/               # 数据模型
├── common/              # 公共工具
│   ├── errors/          # 错误码
│   ├── middleware/      # 中间件
│   └── utils/           # 工具函数
└── main.go              # 入口文件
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
| auth | ⬜ 未开始 | 认证模块 |
| character | ⬜ 未开始 | 角色管理 |
| conversation | ⬜ 未开始 | 会话管理 |
| ws | ⬜ 未开始 | WebSocket 通信 |

## 配置文件

`api/etc/config.yaml`:

```yaml
Name: ai-chat
Host: 0.0.0.0
Port: 8000

Database:
  Host: localhost:3306
  User: root
  Password: "123456"
  DBName: ai_chat

Redis:
  Host: localhost:6379

Auth:
  Secret: your-jwt-secret
  Expire: 604800

AiService:
  Host: localhost:50051
```

## 常用命令

```bash
go run main.go           # 启动服务
go mod tidy              # 整理依赖
go test ./...            # 运行测试
go build -o bin/server   # 构建
```
