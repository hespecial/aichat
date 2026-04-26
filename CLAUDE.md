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
├── ai-service/             # AI服务 (Python + gRPC)
├── deploy/                 # 部署配置
│   ├── docker-compose.infra.yaml
│   └── sql/                # SQL 文件及初始化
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

```
ai-chat/
├── CLAUDE.md                           # 项目指南（本文件）
├── docs/
│   ├── project-engineering-design.md   # 工程化设计
│   └── superpowers/                    # 模块设计/实现文档
├── web/CLAUDE.md                       # 前端上下文
├── server/CLAUDE.md                    # 后端上下文
└── ai-service/CLAUDE.md                # AI服务上下文
```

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
├── 3.4 server/sse + ai-service/grpc
└── 3.5 web/chat

Phase 4: 语音交互
├── 4.1 ai-service/tts    ✅
├── 4.2 server/sse + tts  ✅
└── 4.3 web/audio         ✅

Phase 5: 技能系统
├── 5.1 ai-service/tools  ✅
└── 5.2 web/skill

Phase 6: 整合与优化
```

## 当前进展

**状态：** Phase 5.1 完成，准备进入 Phase 5.2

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
  - [x] 登录/注册表单 UI（Figma 风格黑白主题 + 左右分栏布局）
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
  - [x] 角色列表页 UI（Figma 风格黑白主题 + 渐变导航栏）
  - [x] 角色卡片组件（头像 + 悬浮效果 + 开始对话按钮）
  - [x] 角色详情弹窗（招呼语 + 技能标签 + 开始对话按钮）
  - [x] 角色 API 对接（getCharacterList, getCharacterDetail）
  - [x] 路由配置（首页重定向到角色列表）
  - [x] 静态资源代理配置

- [x] Phase 3.1 - 后端会话模块
  - [x] 创建会话接口 (POST /api/v1/conversations)
  - [x] 会话列表接口 (GET /api/v1/conversations)
  - [x] 消息历史接口 (GET /api/v1/conversations/:id/messages) — 游标分页
  - [x] 删除会话接口 (DELETE /api/v1/conversations/:id) — 级联删除消息
  - [x] 会话/消息 Model 层（含自定义查询方法）
  - [x] getUserIdFromContext 公共工具方法
  - [x] 错误码扩展（3001 会话不存在、3002 无权访问）

- [x] Phase 3.2 - AI 服务 LLM 适配层
  - [x] LLMConfig 配置管理（pydantic-settings + .env）
  - [x] LLMClient 核心（chat + chat_stream，接收 pre-built messages）
  - [x] 错误处理（LLMError + retryable 标记）
  - [x] 交互式命令行测试入口

- [x] Phase 3.3 - AI 服务对话编排引擎
  - [x] prompt_builder（消息列表拼装纯函数）
  - [x] dialogue_engine（流式对话编排类）
  - [x] LLMClient 接口简化（接收 pre-built messages）

- [x] Phase 3.4 - SSE 流式对话完整链路
  - [x] gRPC proto 定义（ChatStream 服务端流式 RPC）
  - [x] Python gRPC 服务端（ChatServiceServicer 包装 DialogueEngine）
  - [x] Go gRPC client（ServiceContext 持有 gRPC 连接）
  - [x] Go SSE handler（POST /api/v1/conversations/:id/chat，流式返回）
  - [x] 消息持久化（用户消息 + AI 回复自动存入 messages 表）
  - [x] 错误处理（AI 服务不可用/响应异常错误码 5001/5002）
  - [x] REST 超时配置（120s，适配流式响应）
  - [x] 端到端验证通过

- [x] Phase 3.5 - 前端聊天 UI
  - [x] 聊天页面（/chat/:characterId 路由）
  - [x] SSE 流式消息接收（fetch + ReadableStream）
  - [x] 消息气泡组件（角色靠左、用户靠右）
  - [x] 打字机效果（逐字追加 + 闪烁光标）
  - [x] 聊天输入组件（自动扩展、Enter 发送）
  - [x] 历史会话抽屉（切换会话）
  - [x] 会话管理（新建/删除/切换）
  - [x] 角色招呼语展示
  - [x] 构建通过（vue-tsc + vite build）

- [x] Phase 4.1 - AI 服务 TTS 适配层
  - [x] TTSConfig 配置管理（pydantic-settings, TTS_ 前缀, .env）
  - [x] SentenceSplitter 句级切分（按 。！？…；\n 分句）
  - [x] TTSClient 七牛云 WSS TTS 封装（async synthesize, MP3 输出）
  - [x] TTSError 错误封装（retryable 标记）
  - [x] gRPC Proto 扩展（ChatRequest.voice_type + ChatResponse.audio_chunk/sentence_text）
  - [x] ChatServiceServicer TTS 叠加层（可选启用，失败不影响文本流）
  - [x] 句级流式 TTS（LLM 逐字输出 → 分句 → 每句合成音频 → gRPC 流返回）
  - [x] 单元测试 39 个 + 集成测试 7 个，全部通过

- [x] Phase 4.2 - Go 后端 SSE 语音集成
  - [x] Voice Model 生成（goctl from DDL, 含 FindOne + FindOneByType）
  - [x] ServiceContext 接入 VoiceModel
  - [x] chat_stream_logic 集成 TTS（voice 查询 + voice_type 传递 + audio/sentence SSE 事件）
  - [x] 语音降级处理（voice 查询失败不阻塞聊天）
  - [x] TTS 端点修复（openai.qiniu.com + VoiceType header）
  - [x] 端到端验证通过（chunk + sentence + audio SSE 事件）

- [x] Phase 4.3 - 前端音频播放
  - [x] useAudioPlayer 组合式函数（HTMLAudioElement 音频队列、顺序播放、资源释放）
  - [x] SSE 类型扩展（sentence/audio 事件解析）
  - [x] 句级同步打字机（文本缓冲等待音频 → 音频到达后开始打字）
  - [x] 音频等待指示器（"..." 弹跳动画，等待下一句音频合成时显示）
  - [x] AudioWaveform 波形动画组件（5 条竖线，播放时动画）
  - [x] 静音/取消静音按钮（ChatInput 左侧）
  - [x] gRPC 超时配置修复（60s → 300s，解决最后一句话音频丢失）
  - [x] Go-Zero Timeout 中间件禁用（修复 SSE 事件缓冲问题）
  - [x] 端到端验证通过

- [x] Phase 5.1 - AI 服务工具技能系统
  - [x] Tools 模块骨架 + 配置（pydantic-settings, TOOLS_ 前缀）
  - [x] 城市名→adcode 映射表（337 个市级城市）
  - [x] 天气工具（高德天气 API，城市参数动态传入）
  - [x] 新闻工具（百度热搜 API，Top 5）
  - [x] 推演工具（查询用户上一个交谈角色，实现跨角色联动）
  - [x] 工具注册表（OpenAI tools 定义 + 调用分发）
  - [x] LLM Client 改造（StreamEvent + tools 参数 + tool_call 分片累积）
  - [x] Prompt Builder 改造（追加技能提示到 system prompt）
  - [x] Dialogue Engine 改造（tool_call 检测 → 工具执行 → 二次 LLM 请求）
  - [x] gRPC Proto 扩展（SkillInfo + ChatRequest.skills）
  - [x] Go Server 改造（传递 character.skills 到 gRPC）
  - [x] 单元测试 45 个，全部通过

**下一步：** Phase 5.2 - 前端技能展示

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
6. **UI设计系统：** Figma 风格黑白主题，定义在 `web/DESIGN.md`，后续 UI 开发必须遵循该设计规范

## 文档索引

### 顶层文档
| 文档 | 说明 |
|------|------|
| `CLAUDE.md` | 项目总指南（本文件）|
| `docs/project-engineering-design.md` | 顶层工程化设计规范 |
| `web/DESIGN.md` | UI 设计系统（Figma 风格，前端 UI 必须遵循） |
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
