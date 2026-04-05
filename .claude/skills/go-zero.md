---
name: go-zero
description: |
  AI Chat 项目的 go-zero 开发指南。

  **使用此 skill 当：**
  - 创建或修改 REST API 接口
  - 生成 Model 代码
  - 实现 Handler/Logic/Model 三层架构
  - 配置服务上下文和依赖注入
  - 处理 JWT 认证

allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
  - Grep
---

# AI Chat Go-Zero 开发指南

本项目使用 [go-zero](https://github.com/zeromicro/go-zero) 框架开发后端服务。

## 核心架构

### 三层架构

```
HTTP Request → Handler → Logic → Model → Database
                   ↓
           Service Context（依赖注入）
```

| 层级 | 目录 | 职责 |
|------|------|------|
| Handler | `internal/handler/` | HTTP 解析，调用 Logic |
| Logic | `internal/logic/` | 业务逻辑，参数校验 |
| Model | `model/` | 数据库操作，缓存 |
| Service Context | `internal/svc/` | 依赖注入容器 |

### 目录结构

```
server/
├── auth.api                    # API 定义文件
├── auth.go                     # 入口文件
├── etc/
│   └── auth-api.yaml           # 配置文件
├── internal/
│   ├── config/
│   │   └── config.go           # 配置结构体
│   ├── handler/
│   │   ├── routes.go           # 路由注册
│   │   └── *_handler.go        # 处理器
│   ├── logic/
│   │   └── *_logic.go          # 业务逻辑
│   ├── svc/
│   │   └── service_context.go  # 服务上下文
│   └── types/
│       └── types.go            # 请求/响应类型
└── model/
    ├── users.sql               # DDL 文件
    ├── users_model.go          # 自定义方法
    └── users_model_gen.go      # 生成的基础方法
```

## goctl 命令

### API 服务

```bash
# 从 .api 文件生成代码
goctl api go -api auth.api -dir . --style go_zero

# 验证 .api 文件
goctl api validate -api auth.api
```

### Model 生成

```bash
# 从 DDL 文件生成（带缓存）
goctl model mysql ddl -src model/users.sql -dir model -cache --style go_zero

# 从数据库生成
goctl model mysql datasource \
  -url "user:pass@tcp(localhost:3306)/dbname" \
  -table "users" \
  -dir model \
  -cache \
  --style go_zero
```

### 生成后必做

```bash
go mod tidy && go build ./...
```

## API 定义规范

### .api 文件结构

```go
syntax = "v1"

info (
    title:   "API Title"
    desc:    "API Description"
    author:  "author"
    version: "v1"
)

type (
    // 请求结构
    CreateUserRequest {
        Username string `json:"username" validate:"required,min=3,max=20"`
        Password string `json:"password" validate:"required,min=6"`
        Nickname string `json:"nickname,optional"`
    }

    // 响应结构
    CreateUserResponse {
        UserId   int64  `json:"userId"`
        Username string `json:"username"`
    }
)

// 公开接口（无需认证）
@server (
    prefix: /api/v1
)
service user-api {
    @doc "创建用户"
    @handler CreateUser
    post /users (CreateUserRequest) returns (CreateUserResponse)
}

// 需要认证的接口
@server (
    prefix: /api/v1
    jwt:    Auth
)
service user-api {
    @doc "获取用户信息"
    @handler GetUser
    get /users/:id (GetUserRequest) returns (GetUserResponse)
}
```

### 常用标签

| 标签 | 用途 | 示例 |
|------|------|------|
| `json` | JSON 字段名 | `json:"username"` |
| `path` | 路径参数 | `path:"id"` |
| `form` | 查询参数 | `form:"page,default=1"` |
| `header` | HTTP 头 | `header:"Authorization"` |
| `optional` | 可选字段 | `json:"nickname,optional"` |
| `default` | 默认值 | `form:"size,default=10"` |
| `validate` | 验证规则 | `validate:"required,min=3"` |

## Handler 模式

### ✅ 正确模式

```go
func (handler *RegisterHandler) Register(w http.ResponseWriter, r *http.Request) {
    var req types.RegisterRequest
    if err := httpx.Parse(r, &req); err != nil {
        httpx.ErrorCtx(r.Context(), w, err)
        return
    }

    l := logic.NewRegisterLogic(r.Context(), handler.svcCtx)
    resp, err := l.Register(&req)
    if err != nil {
        httpx.ErrorCtx(r.Context(), w, err)
    } else {
        httpx.OkJsonCtx(r.Context(), w, resp)
    }
}
```

**要点：**
- 使用 `httpx.Parse` 解析请求
- 使用 `httpx.ErrorCtx` 和 `httpx.OkJsonCtx`（带 Context）
- 不在 Handler 中写业务逻辑

### ❌ 错误模式

```go
// ❌ 不要在 Handler 中写业务逻辑
func (h *Handler) Bad(w http.ResponseWriter, r *http.Request) {
    user, _ := h.svcCtx.UsersModel.FindOne(ctx, id)  // ❌
    if user.Age < 18 { /* ... */ }                    // ❌
}

// ❌ 不要使用无 Context 的响应
httpx.Error(w, err)           // ❌
json.NewEncoder(w).Encode(x)  // ❌
```

## Logic 模式

### ✅ 正确模式

```go
func (l *RegisterLogic) Register(req *types.RegisterRequest) (*types.RegisterResponse, error) {
    // 1. 参数校验
    if len(req.Username) < 3 {
        return nil, errors.New("用户名太短")
    }

    // 2. 检查用户是否存在
    _, err := l.svcCtx.UsersModel.FindOneByUsername(l.ctx, req.Username)
    if err == nil {
        return nil, errors.New("用户名已存在")
    }
    if !errors.Is(err, model.ErrNotFound) {
        l.Logger.Errorf("查询失败: %v", err)
        return nil, errors.New("系统繁忙")
    }

    // 3. 加密密码
    hashedPassword, _ := bcrypt.GenerateFromPassword([]byte(req.Password), bcrypt.DefaultCost)

    // 4. 创建用户
    result, err := l.svcCtx.UsersModel.Insert(l.ctx, &model.Users{
        Username: req.Username,
        Password: string(hashedPassword),
    })
    if err != nil {
        return nil, errors.New("创建用户失败")
    }

    userId, _ := result.LastInsertId()
    return &types.RegisterResponse{UserId: userId}, nil
}
```

**要点：**
- 所有业务逻辑在 Logic 层
- 使用 `l.ctx` 传递上下文
- 使用 `l.Logger` 记录日志
- 使用 `l.svcCtx` 访问依赖
- 返回语义化错误

## Service Context 模式

### ✅ 正确模式

```go
// internal/config/config.go
type Config struct {
    rest.RestConf
    DataSource string
    Cache      cache.CacheConf
    Auth       struct {
        AccessSecret string
        AccessExpire int64
    }
}

// internal/svc/service_context.go
type ServiceContext struct {
    Config     config.Config
    UsersModel model.UsersModel
}

func NewServiceContext(c config.Config) *ServiceContext {
    conn := sqlx.NewMysql(c.DataSource)
    return &ServiceContext{
        Config:     c,
        UsersModel: model.NewUsersModel(conn, c.Cache),
    }
}
```

### 配置文件

```yaml
# etc/auth-api.yaml
Name: auth-api
Host: 0.0.0.0
Port: 8000

DataSource: root:123456@tcp(localhost:3306)/ai_chat?charset=utf8mb4&parseTime=true&loc=Local

Cache:
  - Host: localhost:6379
    Type: node

Auth:
  AccessSecret: your-jwt-secret
  AccessExpire: 604800
```

## Model 模式

### 生成的方法

```go
// 基础 CRUD（自动生成）
Insert(ctx context.Context, data *Users) (sql.Result, error)
FindOne(ctx context.Context, id int64) (*Users, error)
FindOneByUsername(ctx context.Context, username string) (*Users, error)
Update(ctx context.Context, data *Users) error
Delete(ctx context.Context, id int64) error
```

### 添加自定义方法

```go
// model/users_model.go
type UsersModel interface {
    usersModel
    // 自定义方法
    FindByAgeRange(ctx context.Context, min, max int64) ([]*Users, error)
}

func (m *customUsersModel) FindByAgeRange(ctx context.Context, min, max int64) ([]*Users, error) {
    query := `SELECT * FROM users WHERE age BETWEEN ? AND ?`
    var users []*Users
    err := m.QueryRowsNoCacheCtx(ctx, &users, query, min, max)
    return users, err
}
```

### 错误处理

```go
import "github.com/zeromicro/go-zero/core/stores/sqlc"

user, err := l.svcCtx.UsersModel.FindOne(l.ctx, userId)
if err != nil {
    if errors.Is(err, sqlc.ErrNotFound) {
        return nil, errors.New("用户不存在")
    }
    return nil, err
}
```

## JWT 认证

### 生成 Token

```go
import "github.com/golang-jwt/jwt/v4"

now := time.Now().Unix()
expireAt := now + l.svcCtx.Config.Auth.AccessExpire

claims := jwt.MapClaims{
    "userId":   user.Id,
    "username": user.Username,
    "exp":      expireAt,
    "iat":      now,
}
token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
tokenString, _ := token.SignedString([]byte(l.svcCtx.Config.Auth.AccessSecret))
```

### 获取认证用户

```go
// go-zero 自动将 JWT claims 注入到 context
func (l *ProfileLogic) Profile() (*types.ProfileResponse, error) {
    userIdVal := l.ctx.Value("userId")
    if userIdVal == nil {
        return nil, errors.New("未登录")
    }

    userId, ok := userIdVal.(int64)
    if !ok {
        return nil, errors.New("Token无效")
    }

    // ...
}
```

## 常见问题

### 1. 缓存配置错误

```go
// ❌ 错误
redisCache := cache.CacheConf{
    Host: c.Redis.Host,  // ❌
    Type: c.Redis.Type,  // ❌
}

// ✅ 正确
Cache:
  - Host: localhost:6379
    Type: node
```

### 2. 文件命名风格

```bash
# 使用 --style go_zero 生成下划线风格
goctl api go -api auth.api -dir . --style go_zero

# 生成的文件
register_handler.go    # ✅
register_logic.go      # ✅
users_model.go         # ✅
```

### 3. 依赖问题

```bash
# 生成后运行
go mod tidy
go build ./...
```

## 本项目常用命令

```bash
# 生成 API 代码
cd server && goctl api go -api auth.api -dir . --style go_zero

# 生成 Model 代码
cd server && goctl model mysql ddl -src model/users.sql -dir model -cache --style go_zero

# 启动服务
cd server && go run auth.go -f etc/auth-api.yaml

# 测试
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"123456"}'
```

## 参考资源

- [go-zero 官方文档](https://go-zero.dev)
- [zero-skills](https://github.com/zeromicro/zero-skills)
- [goctl 命令参考](https://go-zero.dev/docs/tutorials/cli/overview)
