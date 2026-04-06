# AI Chat - CLAUDE 项目指南

> 本文件为 Claude Code 提供项目上下文，确保新会话能快速理解项目状态和规范。

## 项目概述

**AI Chat** 是一个基于大语言模型的角色扮演对话平台，支持用户与预设角色进行沉浸式对话。

**核心功能：**
- 用户体系（注册/登录）
- 角色管理（预设角色库：历史、文学、二次元）
- 文字聊天（流式输出、打字机效果）
- 语音交互（TTS自动播报、PTT按键对讲）
- 角色技能系统（基于MCP协议，如天气查询、新闻查询）

**技术栈：**
| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Pinia + Vite |
| 后端 | Go + Go-Zero（单体架构，可演进微服务） |
| AI服务 | Python + uv + gRPC |
| 数据库 | MySQL 8.0 + Redis |
| 部署 | Docker Compose |

## 开发约束

| 约束项 | 说明 |
|--------|------|
| 开发模式 | 个人开发 |
| 时间周期 | 毕业设计，1-2个月 |
| 技术背景 | 熟悉Go后端，流式通信新手 |
| 开发环境 | 本地运行代码，基础设施(MySQL/Redis)使用Docker |
| Python管理 | 使用 uv 进行依赖管理 |

## 工程化规范

### 项目结构

```
ai-chat/
├── web/                    # 前端项目
├── server/                 # 后端服务 (Go + Go-Zero)
│   └── assets/             # 静态资源
│       └── avatars/        # 角色头像
├── ai-service/             # AI服务 (Python + gRPC)
├── deploy/                 # 部署配置
│   ├── docker-compose.yaml
│   ├── docker-compose.infra.yaml
│   └── sql/                # SQL 文件
│       ├── init_db.sh      # 初始化数据库脚本
│       ├── reset_db.sh     # 重置数据库脚本
│       ├── tables/         # 按表拆分的 DDL
│       │   ├── users.sql
│       │   ├── characters.sql
│       │   ├── voice.sql   # 音色表
│       │   ├── conversations.sql
│       │   └── messages.sql
│       └── seeds/          # 种子数据
│           ├── characters.sql
│           └── voice.sql
├── scripts/                # 开发脚本
├── docs/                   # 项目文档
├── Makefile
└── CLAUDE.md              # 本文件
```

### Git 规范

**分支策略：** main + feature/xxx + fix/xxx

**Commit 规范：**
```
<type>(<scope>): <subject>

feat(chat): 实现流式对话WebSocket连接
fix(voice): 修复音频播放队列顺序问题
```

### 编码规范

**前端（Vue 3 + TS）：**
- 组件文件：PascalCase（`ChatView.vue`）
- 组合式函数：camelCase + use前缀（`useWebSocket.ts`）
- 使用组合式API，避免Options API

**后端（Go）：**
- 遵循 Go-Zero 标准目录结构
- 文件名：小写+下划线（`chat_ws.go`）
- 统一错误码定义

**Python（AI服务）：**
- 遵循 PEP 8
- 使用类型注解
- 类：PascalCase，函数/变量：snake_case

## 分层设计规范

采用**分层设计、逐层细化**的方式：

```
ai-chat/
├── CLAUDE.md                           # Level 0: 顶层项目指南（本文件）
├── docs/
│   ├── project-engineering-design.md   # Level 1: 项目工程化设计
│   ├── superpowers/
│   │   ├── specs/                      # Level 2: 模块设计规范
│   │   │   ├── 2026-04-05-auth-backend-design.md
│   │   │   ├── 2026-04-05-auth-frontend-design.md
│   │   │   └── 2026-04-06-character-backend-design.md
│   │   └── plans/                      # Level 3: 模块实现计划
│   │       ├── 2026-04-05-auth-backend-implementation.md
│   │       └── 2026-04-06-character-backend-implementation.md
│   └── modules/                        # Level 3: 模块详细设计（可选）
├── web/CLAUDE.md                       # 子工程上下文指南
├── server/CLAUDE.md                    # 子工程上下文指南
└── ai-service/CLAUDE.md                # 子工程上下文指南
```

### 文档层次说明

| 层级 | 位置 | 内容 |
|------|------|------|
| Level 0 | `CLAUDE.md` | 项目概述、全局规范、当前进展 |
| Level 1 | `docs/project-engineering-design.md` | 工程化设计、技术选型 |
| Level 2 | `docs/superpowers/specs/*.md` | 模块设计规范（接口、数据结构） |
| Level 3 | `docs/superpowers/plans/*.md` | 模块实现计划（步骤、检查点） |
| 子工程 | `{子工程}/CLAUDE.md` | 子工程专属上下文（技术栈、命令、进展） |

### 子工程 CLAUDE.md 内容要求

**子工程 CLAUDE.md 内容要求：**
1. 该子工程的技术栈和依赖
2. 目录结构说明
3. 编码规范（该子工程专属）
4. 当前模块进展
5. 关键配置和环境变量
6. 常用命令

**Superpower 最小执行单位：** 子工程下的单个模块

```bash
# 正确用法
/brainstorming docs/superpowers/specs/2026-04-05-auth-backend-design.md

# 错误用法（范围太大）
/brainstorming 整个项目
```

## 渐进式开发流程

**单个模块完整流程：** 设计 → 开发 → 测试 → 验证 → 下一模块

**模块开发顺序：**

```
Phase 0: 项目初始化
├── 0.1 项目骨架搭建
└── 0.2 基础设施服务 (MySQL/Redis)

Phase 1: 核心用户体系
├── 1.1 server/auth      # 后端认证模块
└── 1.2 web/auth         # 前端登录注册页

Phase 2: 角色系统
├── 2.1 server/character
└── 2.2 web/character

Phase 3: 核心对话流程
├── 3.1 server/conversation
├── 3.2 ai-service/llm
├── 3.3 ai-service/dialogue
├── 3.4 server/ws
└── 3.5 web/chat

Phase 4: 语音交互
├── 4.1 ai-service/tts
├── 4.2 ai-service/stt
└── 4.3 web/audio

Phase 5: 技能系统
├── 5.1 ai-service/mcp
└── 5.2 web/skill

Phase 6: 整合与优化
```

## 当前进展

**状态：** Phase 2.2 完成，准备进入 Phase 3.1

**已完成：**
- [x] 需求文档分析
- [x] 顶层工程化设计规范
- [x] CLAUDE.md 创建
- [x] Phase 0 - 项目初始化
  - [x] 项目骨架搭建
  - [x] 基础设施服务 (MySQL/Redis)
  - [x] 数据库初始化
- [x] Model 目录结构重组（按业务模块）
- [x] zero-skills 知识库集成
- [x] Phase 1.1 - 后端认证模块
  - [x] 用户注册接口 (POST /api/v1/auth/register)
  - [x] 用户登录接口 (POST /api/v1/auth/login)
  - [x] 用户信息接口 (GET /api/v1/auth/profile)
  - [x] 统一错误码定义
  - [x] 统一响应格式
  - [x] JWT Token 生成
  - [x] bcrypt 密码加密
- [x] Phase 1.2 - 前端登录注册页
  - [x] 登录/注册表单 UI（科技蓝渐变 + 玻璃态设计）
  - [x] 表单验证（用户名、密码规则）
  - [x] API 对接（注册、登录、获取用户信息）
  - [x] JWT Token 持久化（localStorage）
  - [x] 路由守卫（登录态检查）
  - [x] 浏览器密码管理器兼容（autocomplete 属性）
- [x] Phase 2 数据准备
  - [x] 新增 voice 音色表（38条音色数据）
  - [x] characters 表添加 voice_id 外键
  - [x] skills 字段规范更新：`[{"name": "技能名", "id": "技能标识", "desc": "技能描述"}]`
  - [x] 角色头像导入（李白、林黛玉、诸葛亮、孙悟空、小红帽）
  - [x] 角色音色分配（古装、温婉、磁性、猴哥、动漫）
  - [x] 诸葛亮专属技能设置：观星(weather)、八卦(news)、推演(deduction)
- [x] Phase 2.1 - 后端角色模块
  - [x] 角色列表接口 (GET /api/v1/characters)
  - [x] 角色详情接口 (GET /api/v1/characters/:id)
  - [x] 头像静态资源服务 (GET /static/avatars/:filename)
  - [x] 新增 greeting 招呼语字段
  - [x] 统一 API 文件 (aichat.api)

- [x] Phase 2.2 - 前端角色模块
  - [x] 角色列表页 UI（科技蓝渐变 + 玻璃态卡片设计）
  - [x] 角色卡片组件（头像 + 悬浮效果 + 开始对话按钮）
  - [x] 角色详情弹窗（招呼语 + 技能标签 + 开始对话按钮）
  - [x] 角色 API 对接（getCharacterList, getCharacterDetail）
  - [x] 路由配置（首页重定向到角色列表）
  - [x] 静态资源代理配置

**下一步：** Phase 3.1 - 后端会话模块

**数据库表结构：**
| 表名 | 说明 | 关联 |
|------|------|------|
| users | 用户表 | - |
| characters | 角色表（含 greeting 招呼语字段） | voice_id → voice.id |
| voice | 音色表 | - |
| conversations | 会话表 | user_id → users.id |
| messages | 消息表 | conversation_id → conversations.id |

## 工作目录规则

**重要：** 各子工程独立，命令必须在正确目录执行。

| 目录 | 命令类型 | 示例 |
|------|----------|------|
| `ai-chat/` (根目录) | Makefile | `make infra`, `make init-db`, `make dev` |
| `server/` | Go | `go run aichat.go -f etc/aichat.yaml`, `goctl api go ...` |
| `web/` | npm | `npm run dev`, `npm run build` |
| `ai-service/` | uv | `uv run python -m app.main`, `uv sync` |

**Bash 命令规范：** 必须使用 `cd <目录> && <命令>` 或绝对路径确保工作目录正确。

```bash
# 正确示例
cd /Users/luxiao/project/ai-chat/server && go run aichat.go -f etc/aichat.yaml
cd /Users/luxiao/project/ai-chat/web && npm run dev

# 错误示例（在错误目录执行）
go run aichat.go  # ❌ 如果当前不在 server/ 目录
```

## 常用命令

```bash
# 基础设施
make infra         # 启动 MySQL + Redis
make infra-down    # 停止基础设施
make init-db       # 初始化数据库（创建表+导入种子数据）
make reset-db      # 重置数据库（交互式确认）

# 依赖安装
make deps          # 安装所有依赖

# 开发
cd web && npm run dev                       # 前端
cd server && go run aichat.go -f etc/aichat.yaml  # 后端
cd ai-service && uv run python -m app.main  # AI服务

# 测试
make test-api      # 运行 API 测试脚本

# Proto生成
make proto
```

## 关键设计决策

1. **开发环境模式：** 代码本地运行，基础设施Docker化
2. **Python包管理：** 使用 uv（非pip/poetry）
3. **Git工作流：** 简化版，main + feature分支
4. **工程化程度：** 轻量务实，满足毕业设计即可
5. **开发方式：** 渐进式，单模块完整流程后再进入下一个

## 文档索引

### 顶层文档
| 文档 | 说明 |
|------|------|
| `CLAUDE.md` | 项目总指南（本文件）|
| `docs/project-engineering-design.md` | 顶层工程化设计规范 |
| `/Users/luxiao/Downloads/AI Chat.docx` | 原始需求文档 |

### 子工程文档
| 文档 | 说明 | 状态 |
|------|------|------|
| `web/CLAUDE.md` | 前端子工程指南 | ✅ 已创建 |
| `server/CLAUDE.md` | 后端子工程指南 | ✅ 已创建 |
| `ai-service/CLAUDE.md` | AI服务子工程指南 | ✅ 已创建 |

### 模块设计文档
| 文档 | 说明 |
|------|------|
| `docs/superpowers/specs/` | 模块设计规范（接口、数据结构） |
| `docs/superpowers/plans/` | 模块实现计划（步骤、检查点） |

### 知识库
| 文档 | 说明 |
|------|------|
| `.claude/skills/SKILL.md` | go-zero 技能入口 |
| `.claude/skills/references/` | REST API、RPC、数据库、韧性模式参考 |
| `.claude/skills/best-practices/` | 最佳实践 |
