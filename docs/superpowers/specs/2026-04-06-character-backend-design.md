# Phase 2.1 后端角色模块设计

> 创建日期：2026-04-06

## 概述

实现角色模块的后端 API，包括角色列表、角色详情接口，以及头像静态资源服务。

## 需求

### 功能需求

1. 角色列表接口：返回所有角色概览信息
2. 角色详情接口：返回指定角色的完整信息
3. 头像静态资源服务：提供角色头像图片访问

### 非功能需求

- 角色接口公开访问，无需登录认证
- 不暴露系统提示词（system_prompt）给前端
- 不暴露音色信息（voice_id）给前端
- 新增招呼语（greeting）字段，用于角色首次互动

## 数据库变更

### 表结构修改

在 `characters` 表新增 `greeting` 字段：

```sql
-- deploy/sql/tables/characters.sql
CREATE TABLE IF NOT EXISTS characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '角色名称',
    description TEXT COMMENT '角色描述',
    greeting VARCHAR(255) DEFAULT '' COMMENT '招呼语',
    avatar VARCHAR(255) DEFAULT '' COMMENT '头像URL',
    system_prompt TEXT COMMENT '系统提示词',
    skills JSON COMMENT '技能列表 [{"name": "技能名", "id": "技能标识"}]',
    voice_id BIGINT COMMENT '音色ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_voice_id (voice_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色表';
```

### 种子数据

更新 5 个角色的招呼语：

| 角色 | 招呼语 |
|------|--------|
| 李白 | 举杯邀月，诗酒相待，阁下可是知音？ |
| 林黛玉 | 花影微凉，清风入梦，不知公子何来？ |
| 诸葛亮 | 亮在此静候，愿闻阁下高见。 |
| 孙悟空 | 俺老孙在此！你是何方来客？ |
| 小红帽 | 你好呀！我正要去看望外婆呢～ |

## API 设计

### 接口列表

| 接口 | 路径 | 方法 | 认证 | 说明 |
|------|------|------|------|------|
| 角色列表 | /api/v1/characters | GET | 无 | 返回所有角色 |
| 角色详情 | /api/v1/characters/:id | GET | 无 | 返回指定角色 |

### 角色列表

**请求：**
```
GET /api/v1/characters
```

**响应：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "characters": [
      {
        "id": 1,
        "name": "李白",
        "description": "诗仙纵酒，仗剑天涯",
        "avatar": "/static/avatars/libai.png"
      }
    ]
  }
}
```

**说明：** 返回所有角色的概览信息，不包含 systemPrompt、skills、greeting

### 角色详情

**请求：**
```
GET /api/v1/characters/:id
```

**响应：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "name": "李白",
    "description": "诗仙纵酒，仗剑天涯",
    "avatar": "/static/avatars/libai.png",
    "greeting": "举杯邀月，诗酒相待，阁下可是知音？",
    "skills": []
  }
}
```

**说明：** 返回角色的完整信息，包含 greeting 和 skills，但不包含 systemPrompt

### 静态资源

**请求：**
```
GET /static/avatars/:filename
```

**说明：** 返回角色头像图片，由 Go 后端通过 http.FileServer 提供

## 错误码

| 错误码 | HTTP 状态 | 说明 |
|--------|----------|------|
| 0 | 200 | 成功 |
| 2001 | 404 | 角色不存在 |

在 `common/errors/errors.go` 中新增：

```go
var (
    // 角色模块错误码 2000-2099
    ErrCharacterNotFound = New(2001, "角色不存在")
)
```

## 目录结构

```
server/
├── api/
│   └── character.api              # 新增：角色 API 定义
├── model/
│   └── character/
│       ├── characters_model.go       # 新增：自定义方法
│       ├── characters_model_gen.go   # 生成：CRUD 方法
│       └── vars.go                   # 生成：错误变量
├── internal/
│   ├── handler/character/
│   │   ├── character_list_handler.go    # 新增：列表处理器
│   │   └── character_detail_handler.go  # 新增：详情处理器
│   └── logic/character/
│       ├── character_list_logic.go      # 新增：列表业务逻辑
│       └── character_detail_logic.go    # 新增：详情业务逻辑
└── aichat.go                      # 修改：添加静态文件服务

deploy/sql/tables/
└── characters.sql                 # 修改：添加 greeting 字段

deploy/sql/seeds/
└── characters.sql                 # 修改：添加招呼语数据
```

## 实现步骤

1. **修改数据库 DDL** - 在 `deploy/sql/tables/characters.sql` 添加 `greeting` 字段
2. **更新种子数据** - 在 `deploy/sql/seeds/characters.sql` 添加招呼语
3. **重置数据库** - 执行 `make reset-db`
4. **生成 Model** - 使用 goctl 生成 character model
5. **编写 API 定义** - 创建 `server/api/character.api`
6. **生成代码** - 使用 goctl 生成 handler 和 types
7. **实现 Handler** - 编写列表和详情处理器
8. **实现 Logic** - 编写业务逻辑
9. **配置静态文件服务** - 修改 `aichat.go`
10. **测试接口** - 验证功能

## 静态文件服务配置

在 `aichat.go` 入口文件中添加静态文件路由：

```go
// 静态文件服务 - 角色头像
server.AddRoutes([]rest.Route{
    {
        Method:  http.MethodGet,
        Path:    "/static/avatars/:filename",
        Handler: http.StripPrefix("/static/avatars/",
            http.FileServer(http.Dir("./assets/avatars"))).ServeHTTP,
    },
})
```

## 注意事项

1. **安全考虑**
   - `system_prompt` 仅供后端 AI 服务使用，绝不暴露给前端
   - `voice_id` 是内部配置，不对外暴露

2. **数据一致性**
   - 列表接口不返回 greeting 和 skills，减少数据传输
   - 详情接口返回完整信息，但排除敏感字段

3. **扩展性**
   - 当前不分页，后续角色增多时可添加分页支持
   - 静态文件服务后续可迁移至 CDN
