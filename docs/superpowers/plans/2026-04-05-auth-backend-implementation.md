# Auth Module Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement user authentication (register, login, profile) with JWT tokens and bcrypt password hashing.

**Architecture:** Three-layer REST API pattern (Handler → Logic → Model). JWT authentication handled by go-zero's built-in middleware. Passwords hashed with bcrypt. Custom error codes for API responses.

**Tech Stack:** Go 1.21, Go-Zero 1.5.0, golang-jwt/jwt/v4, golang.org/x/crypto (bcrypt), MySQL 8.0

---

## File Structure

```
server/
├── internal/
│   ├── logic/auth/
│   │   ├── register_logic.go    # ✏️ Implement
│   │   ├── login_logic.go       # ✏️ Implement
│   │   └── profile_logic.go     # ✏️ Implement
│   └── types/
│       └── types.go             # Already generated
├── common/
│   ├── errors/
│   │   └── errors.go            # 🆕 Create - custom error codes
│   └── utils/
│       ├── password.go          # 🆕 Create - bcrypt utilities
│       └── jwt.go               # 🆕 Create - JWT utilities
└── model/user/
    ├── users_model.go           # ✏️ Add custom methods
    ├── users_model_gen.go       # ✅ Already generated
    └── vars.go                  # ✏️ Extend with business errors
```

---

## Task 1: Create Common Error Codes

**Files:**
- Create: `server/common/errors/errors.go`

**Purpose:** Define unified error codes for API responses matching the design document.

- [ ] **Step 1: Create errors package**

```go
// server/common/errors/errors.go
package errors

import (
	"fmt"
	"net/http"
)

// Code represents an error code
type Code int

const (
	CodeSuccess         Code = 0
	CodeParamError      Code = 1001
	CodeUsernameExists  Code = 1002
	CodeLoginFailed     Code = 1003
	CodeTokenInvalid    Code = 1004
	CodeTokenExpired    Code = 1005
	CodeUserNotFound    Code = 1006
	CodeInternalError   Code = 1000
)

// Error represents a business error with code and message
type Error struct {
	Code    Code
	Message string
}

func (e *Error) Error() string {
	return e.Message
}

// New creates a new Error
func New(code Code, message string) *Error {
	return &Error{Code: code, Message: message}
}

// Newf creates a new Error with formatted message
func Newf(code Code, format string, args ...interface{}) *Error {
	return &Error{Code: code, Message: fmt.Sprintf(format, args...)}
}

// Predefined errors
var (
	ErrParamError     = New(CodeParamError, "参数错误")
	ErrUsernameExists = New(CodeUsernameExists, "用户名已存在")
	ErrLoginFailed    = New(CodeLoginFailed, "用户名或密码错误")
	ErrTokenInvalid   = New(CodeTokenInvalid, "Token无效")
	ErrTokenExpired   = New(CodeTokenExpired, "Token已过期")
	ErrUserNotFound   = New(CodeUserNotFound, "用户不存在")
	ErrInternalError  = New(CodeInternalError, "服务器内部错误")
)

// HTTPStatus maps error code to HTTP status
func HTTPStatus(code Code) int {
	switch code {
	case CodeSuccess:
		return http.StatusOK
	case CodeParamError, CodeUsernameExists:
		return http.StatusBadRequest
	case CodeLoginFailed, CodeTokenInvalid, CodeTokenExpired:
		return http.StatusUnauthorized
	case CodeUserNotFound:
		return http.StatusNotFound
	default:
		return http.StatusInternalServerError
	}
}
```

- [ ] **Step 2: Commit**

```bash
git add server/common/errors/errors.go
git commit -m "feat(server): add common error codes for auth module"
```

---

## Task 2: Create Password Utility

**Files:**
- Create: `server/common/utils/password.go`

**Purpose:** Wrap bcrypt functions for password hashing and verification.

- [ ] **Step 1: Create password utility**

```go
// server/common/utils/password.go
package utils

import (
	"golang.org/x/crypto/bcrypt"
)

const (
	// DefaultCost is the default bcrypt cost (2^10 rounds)
	DefaultCost = 10
)

// HashPassword hashes a password using bcrypt
func HashPassword(password string) (string, error) {
	bytes, err := bcrypt.GenerateFromPassword([]byte(password), DefaultCost)
	if err != nil {
		return "", err
	}
	return string(bytes), nil
}

// CheckPassword verifies a password against a hash
// Returns true if the password matches the hash
func CheckPassword(password, hash string) bool {
	err := bcrypt.CompareHashAndPassword([]byte(hash), []byte(password))
	return err == nil
}
```

- [ ] **Step 2: Commit**

```bash
git add server/common/utils/password.go
git commit -m "feat(server): add bcrypt password utility"
```

---

## Task 3: Create JWT Utility

**Files:**
- Create: `server/common/utils/jwt.go`

**Purpose:** Generate JWT tokens with user claims for authentication.

- [ ] **Step 1: Create JWT utility**

```go
// server/common/utils/jwt.go
package utils

import (
	"time"

	"github.com/golang-jwt/jwt/v4"
)

// Claims represents the JWT claims
type Claims struct {
	UserID   int64  `json:"userId"`
	Username string `json:"username"`
	jwt.RegisteredClaims
}

// GenerateToken generates a JWT token
func GenerateToken(userID int64, username, secret string, expireSeconds int64) (string, int64, error) {
	now := time.Now()
	expireAt := now.Add(time.Duration(expireSeconds) * time.Second).Unix()

	claims := Claims{
		UserID:   userID,
		Username: username,
		RegisteredClaims: jwt.RegisteredClaims{
			ExpiresAt: jwt.NewNumericDate(time.Unix(expireAt, 0)),
			IssuedAt:  jwt.NewNumericDate(now),
			NotBefore: jwt.NewNumericDate(now),
		},
	}

	token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
	tokenString, err := token.SignedString([]byte(secret))
	if err != nil {
		return "", 0, err
	}

	return tokenString, expireAt, nil
}
```

- [ ] **Step 2: Commit**

```bash
git add server/common/utils/jwt.go
git commit -m "feat(server): add JWT token generation utility"
```

---

## Task 4: Add Model Custom Methods

**Files:**
- Modify: `server/model/user/users_model.go`

**Purpose:** Add FindByUsername method interface declaration (already exists in generated code, need to ensure interface is correct).

- [ ] **Step 1: Verify and update model interface**

The generated code already includes `FindOneByUsername`. We need to ensure the custom model interface exposes it properly.

```go
// server/model/user/users_model.go
package user

import (
	"context"
	"database/sql"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

var _ UsersModel = (*customUsersModel)(nil)

type (
	// UsersModel is an interface to be customized, add more methods here,
	// and implement the added methods in customUsersModel.
	UsersModel interface {
		usersModel
		// Custom methods can be added here if needed
		// The generated methods (Insert, FindOne, FindOneByUsername, Update, Delete) are already available
	}

	customUsersModel struct {
		*defaultUsersModel
	}
)

// NewUsersModel returns a model for the database table.
func NewUsersModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) UsersModel {
	return &customUsersModel{
		defaultUsersModel: newUsersModel(conn, c, opts...),
	}
}

// The following methods are already provided by usersModel (generated):
// - Insert(ctx context.Context, data *Users) (sql.Result, error)
// - FindOne(ctx context.Context, id int64) (*Users, error)
// - FindOneByUsername(ctx context.Context, username string) (*Users, error)
// - Update(ctx context.Context, data *Users) error
// - Delete(ctx context.Context, id int64) error
```

- [ ] **Step 2: Commit**

```bash
git add server/model/user/users_model.go
git commit -m "docs(server): clarify model interface methods"
```

---

## Task 5: Implement Register Logic

**Files:**
- Modify: `server/internal/logic/auth/register_logic.go`

**Purpose:** Implement user registration with validation, password hashing, and user creation.

- [ ] **Step 1: Implement register logic**

```go
// server/internal/logic/auth/register_logic.go
package auth

import (
	"context"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/logx"
)

type RegisterLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 用户注册
func NewRegisterLogic(ctx context.Context, svcCtx *svc.ServiceContext) *RegisterLogic {
	return &RegisterLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *RegisterLogic) Register(req *types.RegisterRequest) (resp *types.RegisterResponse, err error) {
	// 1. 参数校验
	if len(req.Username) < 3 || len(req.Username) > 20 {
		return nil, errors.New(errors.CodeParamError, "用户名长度必须在3-20个字符之间")
	}
	if len(req.Password) < 6 || len(req.Password) > 20 {
		return nil, errors.New(errors.CodeParamError, "密码长度必须在6-20个字符之间")
	}

	// 2. 检查用户名是否已存在
	_, err = l.svcCtx.UsersModel.FindOneByUsername(l.ctx, req.Username)
	if err == nil {
		return nil, errors.ErrUsernameExists
	}
	if err != user.ErrNotFound {
		l.Logger.Errorf("failed to check username: %v", err)
		return nil, errors.ErrInternalError
	}

	// 3. 加密密码
	hashedPassword, err := utils.HashPassword(req.Password)
	if err != nil {
		l.Logger.Errorf("failed to hash password: %v", err)
		return nil, errors.ErrInternalError
	}

	// 4. 创建用户
	nickname := req.Nickname
	if nickname == "" {
		nickname = req.Username
	}

	result, err := l.svcCtx.UsersModel.Insert(l.ctx, &user.Users{
		Username: req.Username,
		Password: hashedPassword,
		Nickname: nickname,
		Avatar:   "",
	})
	if err != nil {
		l.Logger.Errorf("failed to insert user: %v", err)
		return nil, errors.ErrInternalError
	}

	userId, _ := result.LastInsertId()

	return &types.RegisterResponse{
		UserId:   userId,
		Username: req.Username,
	}, nil
}
```

- [ ] **Step 2: Commit**

```bash
git add server/internal/logic/auth/register_logic.go
git commit -m "feat(server): implement user registration logic"
```

---

## Task 6: Implement Login Logic

**Files:**
- Modify: `server/internal/logic/auth/login_logic.go`

**Purpose:** Implement user login with credential validation, JWT token generation.

- [ ] **Step 1: Implement login logic**

```go
// server/internal/logic/auth/login_logic.go
package auth

import (
	"context"

	"ai-chat/common/errors"
	"ai-chat/common/utils"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/logx"
)

type LoginLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

// 用户登录
func NewLoginLogic(ctx context.Context, svcCtx *svc.ServiceContext) *LoginLogic {
	return &LoginLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *LoginLogic) Login(req *types.LoginRequest) (resp *types.LoginResponse, err error) {
	// 1. 参数校验
	if req.Username == "" || req.Password == "" {
		return nil, errors.New(errors.CodeParamError, "用户名和密码不能为空")
	}

	// 2. 查询用户
	u, err := l.svcCtx.UsersModel.FindOneByUsername(l.ctx, req.Username)
	if err != nil {
		if err == user.ErrNotFound {
			return nil, errors.ErrLoginFailed
		}
		l.Logger.Errorf("failed to find user: %v", err)
		return nil, errors.ErrInternalError
	}

	// 3. 验证密码
	if !utils.CheckPassword(req.Password, u.Password) {
		return nil, errors.ErrLoginFailed
	}

	// 4. 生成 JWT Token
	token, expireAt, err := utils.GenerateToken(
		u.Id,
		u.Username,
		l.svcCtx.Config.Auth.AccessSecret,
		l.svcCtx.Config.Auth.AccessExpire,
	)
	if err != nil {
		l.Logger.Errorf("failed to generate token: %v", err)
		return nil, errors.ErrInternalError
	}

	return &types.LoginResponse{
		Token:    token,
		ExpireAt: expireAt,
		User: types.UserInfo{
			Id:       u.Id,
			Username: u.Username,
			Nickname: u.Nickname,
			Avatar:   u.Avatar,
		},
	}, nil
}
```

- [ ] **Step 2: Commit**

```bash
git add server/internal/logic/auth/login_logic.go
git commit -m "feat(server): implement user login logic with JWT token"
```

---

## Task 7: Implement Profile Logic

**Files:**
- Modify: `server/internal/logic/auth/profile_logic.go`

**Purpose:** Implement profile retrieval using JWT payload (userId from context).

- [ ] **Step 1: Implement profile logic**

```go
// server/internal/logic/auth/profile_logic.go
package auth

import (
	"context"
	"encoding/json"
	"strconv"

	"ai-chat/common/errors"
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
	// 1. 从 context 中获取用户ID (go-zero JWT中间件会将payload存入context)
	// JWT payload 格式: {"userId": 1, "username": "test"}
	userId, err := l.getUserIdFromContext()
	if err != nil {
		return nil, errors.ErrTokenInvalid
	}

	// 2. 查询用户信息
	u, err := l.svcCtx.UsersModel.FindOne(l.ctx, userId)
	if err != nil {
		l.Logger.Errorf("failed to find user: %v", err)
		return nil, errors.ErrUserNotFound
	}

	return &types.ProfileResponse{
		Id:       u.Id,
		Username: u.Username,
		Nickname: u.Nickname,
		Avatar:   u.Avatar,
	}, nil
}

// getUserIdFromContext extracts userId from JWT context
func (l *ProfileLogic) getUserIdFromContext() (int64, error) {
	// go-zero JWT 中间件将 payload 存储在 context 中
	// key 为 "payload"，值为 json.Number 格式的数值或 map
	val := l.ctx.Value("payload")
	if val == nil {
		return 0, errors.ErrTokenInvalid
	}

	// 尝试解析为 map
	switch v := val.(type) {
	case map[string]interface{}:
		if userId, ok := v["userId"]; ok {
			switch id := userId.(type) {
			case float64:
				return int64(id), nil
			case int64:
				return id, nil
			case json.Number:
				return id.Int64()
			case string:
				return strconv.ParseInt(id, 10, 64)
			}
		}
	case int64:
		return v, nil
	case float64:
		return int64(v), nil
	}

	return 0, errors.ErrTokenInvalid
}
```

- [ ] **Step 2: Commit**

```bash
git add server/internal/logic/auth/profile_logic.go
git commit -m "feat(server): implement user profile logic with JWT context extraction"
```

---

## Task 8: Create Response Wrapper Middleware

**Files:**
- Create: `server/common/response/response.go`

**Purpose:** Create unified API response format matching the design document.

- [ ] **Step 1: Create response wrapper**

```go
// server/common/response/response.go
package response

import (
	"net/http"

	"ai-chat/common/errors"

	"github.com/zeromicro/go-zero/rest/httpx"
)

// Response represents the standard API response format
type Response struct {
	Code    int         `json:"code"`
	Message string      `json:"message"`
	Data    interface{} `json:"data,omitempty"`
}

// Success returns a success response
func Success(data interface{}) *Response {
	return &Response{
		Code:    int(errors.CodeSuccess),
		Message: "success",
		Data:    data,
	}
}

// Error returns an error response
func Error(err error) *Response {
	if e, ok := err.(*errors.Error); ok {
		return &Response{
			Code:    int(e.Code),
			Message: e.Message,
		}
	}
	return &Response{
		Code:    int(errors.CodeInternalError),
		Message: err.Error(),
	}
}

// Write writes the response to the HTTP response writer
func Write(w http.ResponseWriter, resp interface{}, err error) {
	if err != nil {
		httpx.WriteJson(w, errors.HTTPStatus(errors.CodeInternalError), Error(err))
		return
	}
	httpx.WriteJson(w, http.StatusOK, Success(resp))
}
```

- [ ] **Step 2: Commit**

```bash
git add server/common/response/response.go
git commit -m "feat(server): add unified API response wrapper"
```

---

## Task 9: Update Handlers to Use Response Wrapper

**Files:**
- Modify: `server/internal/handler/auth/register_handler.go`
- Modify: `server/internal/handler/auth/login_handler.go`
- Modify: `server/internal/handler/auth/profile_handler.go`

**Purpose:** Update handlers to use the unified response format.

- [ ] **Step 1: Update register handler**

```go
// server/internal/handler/auth/register_handler.go
package auth

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/auth"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func RegisterHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.RegisterRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		l := auth.NewRegisterLogic(r.Context(), svcCtx)
		resp, err := l.Register(&req)
		response.Write(w, resp, err)
	}
}
```

- [ ] **Step 2: Update login handler**

```go
// server/internal/handler/auth/login_handler.go
package auth

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/auth"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func LoginHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.LoginRequest
		if err := httpx.Parse(r, &req); err != nil {
			response.Write(w, nil, err)
			return
		}

		l := auth.NewLoginLogic(r.Context(), svcCtx)
		resp, err := l.Login(&req)
		response.Write(w, resp, err)
	}
}
```

- [ ] **Step 3: Update profile handler**

```go
// server/internal/handler/auth/profile_handler.go
package auth

import (
	"net/http"

	"ai-chat/common/response"
	"ai-chat/internal/logic/auth"
	"ai-chat/internal/svc"

	"github.com/zeromicro/go-zero/rest/httpx"
)

func ProfileHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		l := auth.NewProfileLogic(r.Context(), svcCtx)
		resp, err := l.Profile()
		response.Write(w, resp, err)
	}
}
```

- [ ] **Step 4: Commit**

```bash
git add server/internal/handler/auth/
git commit -m "feat(server): update auth handlers with unified response format"
```

---

## Task 10: Verify and Test

**Purpose:** Verify the implementation works correctly.

- [ ] **Step 1: Start infrastructure**

```bash
make infra
```

- [ ] **Step 2: Run the server**

```bash
cd server && go mod tidy && go run aichat.go -f etc/aichat.yaml
```

- [ ] **Step 3: Test registration**

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"123456","nickname":"测试用户"}'
```

Expected response:
```json
{"code":0,"message":"success","data":{"userId":1,"username":"testuser"}}
```

- [ ] **Step 4: Test login**

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"123456"}'
```

Expected response:
```json
{"code":0,"message":"success","data":{"token":"eyJ...","expireAt":1712553600,"user":{...}}}
```

- [ ] **Step 5: Test profile (replace TOKEN with actual token)**

```bash
curl http://localhost:8000/api/v1/auth/profile \
  -H "Authorization: Bearer <TOKEN>"
```

Expected response:
```json
{"code":0,"message":"success","data":{"id":1,"username":"testuser","nickname":"测试用户","avatar":""}}
```

- [ ] **Step 6: Test duplicate registration**

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"123456"}'
```

Expected response:
```json
{"code":1002,"message":"用户名已存在"}
```

---

## Summary

| Task | Description | Files |
|------|-------------|-------|
| 1 | Error codes | `common/errors/errors.go` |
| 2 | Password utility | `common/utils/password.go` |
| 3 | JWT utility | `common/utils/jwt.go` |
| 4 | Model interface | `model/user/users_model.go` |
| 5 | Register logic | `internal/logic/auth/register_logic.go` |
| 6 | Login logic | `internal/logic/auth/login_logic.go` |
| 7 | Profile logic | `internal/logic/auth/profile_logic.go` |
| 8 | Response wrapper | `common/response/response.go` |
| 9 | Handler updates | `internal/handler/auth/*.go` |
| 10 | Verification | Manual API testing |

---

## Verification Checklist

After implementation, verify:
- [ ] `go build` succeeds without errors
- [ ] Registration returns correct response format
- [ ] Login returns JWT token with user info
- [ ] Profile endpoint requires authentication
- [ ] Duplicate username returns error code 1002
- [ ] Invalid credentials return error code 1003
- [ ] All responses follow `{"code": X, "message": "...", "data": {...}}` format
