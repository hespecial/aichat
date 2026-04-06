# server/auth 模块设计

**版本:** V1.0
**日期:** 2026-04-05
**状态:** 已批准

---

## 一、模块概述

### 1.1 功能范围

- 用户注册（用户名 + 密码）
- 用户登录（返回 JWT Token）
- Token 验证中间件（供其他模块使用）

### 1.2 不包含

- 密码找回
- 第三方登录
- 手机/邮箱验证

### 1.3 技术选型

| 项目 | 选择 |
|------|------|
| 认证方式 | 纯 JWT Token |
| 密码加密 | bcrypt |
| 响应格式 | RESTful JSON |
| 架构模式 | Go-Zero 标准结构 |

---

## 二、API 接口设计

### 2.1 接口列表

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| POST | /api/auth/register | 用户注册 | 否 |
| POST | /api/auth/login | 用户登录 | 否 |
| GET | /api/auth/profile | 获取当前用户 | 是 |

### 2.2 注册接口

**POST /api/auth/register**

请求：
```json
{
  "username": "testuser",
  "password": "123456",
  "nickname": "测试用户"
}
```

响应：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "userId": 1,
    "username": "testuser"
  }
}
```

### 2.3 登录接口

**POST /api/auth/login**

请求：
```json
{
  "username": "testuser",
  "password": "123456"
}
```

响应：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "expireAt": 1712553600,
    "user": {
      "id": 1,
      "username": "testuser",
      "nickname": "测试用户",
      "avatar": ""
    }
  }
}
```

### 2.4 获取用户信息

**GET /api/auth/profile**

Header: `Authorization: Bearer <token>`

响应：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "username": "testuser",
    "nickname": "测试用户",
    "avatar": ""
  }
}
```

---

## 三、目录结构

```
server/
├── api/
│   ├── auth.api                    # Auth API 定义文件
│   ├── etc/
│   │   └── config.yaml             # 配置（已存在）
│   └── internal/
│       ├── handler/
│       │   └── auth/
│       │       ├── register_handler.go
│       │       ├── login_handler.go
│       │       └── profile_handler.go
│       ├── logic/
│       │   └── auth/
│       │       ├── register_logic.go
│       │       ├── login_logic.go
│       │       └── profile_logic.go
│       ├── types/
│       │   └── types.go            # goctl 生成
│       └── svc/
│           └── service_context.go  # 服务上下文
│
├── model/
│   └── usermodel.go                # 用户数据模型
│
├── common/
│   ├── errors/
│   │   └── errors.go               # 错误码定义
│   ├── middleware/
│   │   └── jwt.go                  # JWT 认证中间件
│   └── utils/
│       ├── jwt.go                  # JWT 工具函数
│       └── hash.go                 # bcrypt 密码加密
│
├── go.mod
└── main.go                         # 入口（更新）
```

---

## 四、核心逻辑流程

### 4.1 注册流程

```
1. 校验参数（username 3-20字符，password 6-20字符）
2. 检查用户名是否已存在
3. bcrypt 加密密码
4. 创建用户记录
5. 返回用户ID
```

### 4.2 登录流程

```
1. 校验参数
2. 查询用户
3. bcrypt 验证密码
4. 生成 JWT Token（含 userId, username）
5. 返回 Token + 用户信息
```

### 4.3 Token 验证流程（中间件）

```
1. 从 Header 提取 Bearer Token
2. 解析并验证 JWT
3. 将 userId 注入到请求上下文
4. 继续处理请求
```

---

## 五、错误码设计

| 错误码 | HTTP状态 | 说明 |
|--------|----------|------|
| 0 | 200 | 成功 |
| 1001 | 400 | 参数错误 |
| 1002 | 400 | 用户名已存在 |
| 1003 | 401 | 用户名或密码错误 |
| 1004 | 401 | Token 无效 |
| 1005 | 401 | Token 已过期 |
| 1006 | 404 | 用户不存在 |

错误响应格式：
```json
{
  "code": 1002,
  "message": "用户名已存在",
  "data": null
}
```

---

## 六、依赖项

```go
// go.mod 需要的依赖
require (
    github.com/zeromicro/go-zero v1.5.0
    github.com/golang-jwt/jwt/v4 v4.5.0
    golang.org/x/crypto v0.17.0  // bcrypt
    gorm.io/driver/mysql v1.5.0
    gorm.io/gorm v1.25.0
)
```

---

## 七、验证标准

完成后应能：
1. `go run main.go` 启动服务
2. `curl -X POST http://localhost:8000/api/auth/register -d '{"username":"test","password":"123456"}'` 注册成功
3. `curl -X POST http://localhost:8000/api/auth/login -d '{"username":"test","password":"123456"}'` 获取 token
4. `curl -H "Authorization: Bearer <token>" http://localhost:8000/api/auth/profile` 获取用户信息
