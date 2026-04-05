# AI Chat

基于大语言模型的角色扮演对话平台。

## 功能特性

- 🔐 用户体系（注册/登录）
- 👤 角色管理（预设角色库）
- 💬 文字聊天（流式输出、打字机效果）
- 🎙️ 语音交互（TTS 自动播报、PTT 按键对讲）
- 🛠️ 角色技能系统（基于 MCP 协议）

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Pinia + Vite |
| 后端 | Go + Go-Zero |
| AI服务 | Python + uv + gRPC |
| 数据库 | MySQL 8.0 + Redis |
| 部署 | Docker Compose |

## 快速开始

```bash
# 1. 安装依赖
make deps

# 2. 启动基础设施
make infra

# 3. 初始化数据库
make init-db

# 4. 启动开发服务（三个终端）
make dev-web      # 前端 http://localhost:5173
make dev-server   # 后端 http://localhost:8000
make dev-ai       # AI 服务
```

## 常用命令

| 命令 | 说明 |
|------|------|
| `make infra` | 启动 MySQL + Redis + Adminer |
| `make infra-down` | 停止基础设施 |
| `make deps` | 安装所有依赖 |
| `make proto` | 生成 gRPC 代码 |

## 项目结构

```
ai-chat/
├── web/           # 前端项目
├── server/        # 后端服务
├── ai-service/    # AI 服务
├── deploy/        # 部署配置
├── scripts/       # 开发脚本
└── docs/          # 项目文档
```

## 许可证

MIT
