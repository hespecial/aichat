# AI Chat 项目工程化设计规范

**版本:** V1.0
**日期:** 2026-04-05
**状态:** 设计定稿

---

## 一、设计背景

### 1.1 项目概述

AI Chat 是一个基于大语言模型的角色扮演对话平台，支持用户与预设角色进行沉浸式对话，具备文字聊天、语音交互、角色技能系统等核心能力。

### 1.2 设计约束

| 约束项 | 说明 |
|--------|------|
| 开发模式 | 个人开发 |
| 时间周期 | 毕业设计，1-2个月 |
| 技术背景 | 熟悉Go后端，流式通信新手 |
| 开发环境 | 本地运行代码，基础设施(MySQL/Redis)使用Docker |
| Python管理 | 使用uv进行依赖管理 |

### 1.3 设计原则

- **轻量务实**：够用就好，不过度设计
- **快速上手**：统一脚本入口，降低记忆成本
- **便于演示**：Docker环境保证演示稳定
- **可扩展**：保留后续升级空间

---

## 二、分层设计规范

本项目采用**分层设计、逐层细化**的方式进行开发。顶层工程化规范定义整体骨架，各子工程和模块独立进行设计和实现。

### 2.1 设计层级

```
┌─────────────────────────────────────────────────────────┐
│ Level 0: 顶层工程化规范                                   │
│ docs/project-engineering-design.md                      │
│ - 项目目录结构、Git规范、编码规范、通用脚本                │
└─────────────────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌───────────────┐  ┌───────────────┐  ┌───────────────┐
│ Level 1       │  │ Level 1       │  │ Level 1       │
│ web/docs/     │  │ server/docs/  │  │ ai-service/   │
│ web-overall-  │  │ server-overall│  │ docs/         │
│ design.md     │  │ -design.md    │  │ ai-service-   │
│               │  │               │  │ overall-      │
│ 子工程总体设计 │  │ 子工程总体设计 │  │ design.md     │
└───────┬───────┘  └───────┬───────┘  └───────┬───────┘
        │                  │                  │
        ▼                  ▼                  ▼
┌───────────────┐  ┌───────────────┐  ┌───────────────┐
│ Level 2       │  │ Level 2       │  │ Level 2       │
│ modules/      │  │ modules/      │  │ modules/      │
│ - auth        │  │ - auth        │  │ - dialogue    │
│ - chat        │  │ - character   │  │ - mcp         │
│ - audio       │  │ - conversation│  │ - tts/stt     │
│               │  │ - ws          │  │ - llm         │
│ 模块详细设计   │  │ 模块详细设计   │  │ 模块详细设计   │
└───────────────┘  └───────────────┘  └───────────────┘
```

### 2.2 设计文档规范

| 层级 | 文件位置 | 内容要求 |
|------|----------|----------|
| Level 0 | `docs/project-engineering-design.md` | 目录结构、Git规范、编码规范、通用脚本 |
| Level 1 | `{子工程}/docs/{子工程}-overall-design.md` | 子工程架构、模块划分、模块依赖、执行顺序 |
| Level 2 | `{子工程}/docs/modules/{模块}-design.md` | 模块功能设计、接口定义、实现方案 |

### 2.3 Superpower使用规则

**最小执行单位**：子工程下的单个模块

```bash
# 正确：以模块为单位进行brainstorming和planning
/brainstorming server/docs/modules/auth-module-design.md
/brainstorming ai-service/docs/modules/mcp-module-design.md

# 错误：跨子工程或跨模块
/brainstorming 整个项目
/brainstorming server整个服务
```

### 2.4 开发流程

```
1. 完成顶层工程化规范（本设计文档）          ✓ 已完成
2. 为每个子工程编写总体设计文档
   - web/docs/web-overall-design.md
   - server/docs/server-overall-design.md
   - ai-service/docs/ai-service-overall-design.md
3. 按优先级顺序，对每个模块进行详细设计和实现
   - 使用 /brainstorming 进行模块设计
   - 使用 /writing-plans 生成实现计划
   - 使用 /executing-plans 执行实现
```

---

## 三、项目整体结构

```
ai-chat/
├── web/                    # 前端项目 (Vue 3 + TypeScript)
├── server/                 # 后端服务 (Go + Go-Zero)
├── ai-service/             # AI服务 (Python + gRPC)
├── deploy/                 # 部署配置
│   ├── docker-compose.yaml
│   ├── docker-compose.infra.yaml
│   └── sql/
│       └── init.sql
├── scripts/                # 开发脚本
│   ├── dev.sh
│   ├── build.sh
│   └── proto-gen.sh
├── docs/                   # 项目文档
├── Makefile               # 常用命令入口
├── README.md
├── .gitignore
└── .editorconfig
```

---

## 三、前端项目结构（web/）

```
web/
├── public/
│   └── favicon.ico
├── src/
│   ├── views/                    # 页面组件
│   │   ├── LoginView.vue
│   │   ├── HomeView.vue          # 角色大厅
│   │   ├── ChatView.vue          # 聊天页
│   │   └── HistoryView.vue       # 历史会话
│   │
│   ├── components/               # 业务组件
│   │   ├── chat/
│   │   │   ├── MessageBubble.vue
│   │   │   ├── SkillCard.vue
│   │   │   ├── VoiceRecorder.vue
│   │   │   └── AudioPlayer.vue
│   │   ├── character/
│   │   │   └── CharacterCard.vue
│   │   └── common/
│   │       ├── AppHeader.vue
│   │       └── LoadingSpinner.vue
│   │
│   ├── composables/              # 组合式函数
│   │   ├── useWebSocket.ts       # WebSocket连接管理
│   │   ├── useAudioQueue.ts      # 音频播放队列
│   │   └── useAuth.ts            # 认证状态
│   │
│   ├── api/                      # HTTP请求
│   │   ├── index.ts              # axios实例配置
│   │   ├── auth.ts
│   │   ├── character.ts
│   │   └── conversation.ts
│   │
│   ├── stores/                   # Pinia状态
│   │   ├── user.ts
│   │   ├── chat.ts
│   │   └── character.ts
│   │
│   ├── router/
│   │   └── index.ts
│   │
│   ├── types/                    # TypeScript类型
│   │   ├── api.ts
│   │   ├── chat.ts
│   │   └── character.ts
│   │
│   ├── utils/
│   │   └── storage.ts
│   │
│   ├── styles/
│   │   └── main.css
│   │
│   ├── App.vue
│   └── main.ts
│
├── index.html
├── vite.config.ts
├── tsconfig.json
├── package.json
├── Dockerfile
├── nginx.conf
└── .env.development
```

---

## 四、Go后端服务结构（server/）

```
server/
├── api/                          # API网关层
│   ├── etc/
│   │   └── config.yaml           # 服务配置
│   │
│   ├── chat.api                  # Go-Zero API定义文件
│   │
│   └── internal/
│       ├── handler/              # 请求处理器（goctl生成）
│       │
│       ├── logic/                # 业务逻辑层
│       │   ├── auth/
│       │   │   ├── register_logic.go
│       │   │   └── login_logic.go
│       │   ├── character/
│       │   │   ├── list_logic.go
│       │   │   └── detail_logic.go
│       │   ├── conversation/
│       │   │   ├── create_logic.go
│       │   │   ├── list_logic.go
│       │   │   └── messages_logic.go
│       │   └── ws/
│       │       ├── chat_ws.go    # 聊天WebSocket
│       │       └── voice_ws.go   # 语音WebSocket
│       │
│       ├── svc/                  # 服务上下文
│       │   └── service_context.go
│       │
│       └── types/                # 请求/响应类型（goctl生成）
│           └── types.go
│
├── model/                        # 数据模型层
│   ├── usermodel.go
│   ├── charactermodel.go
│   ├── conversationmodel.go
│   └── messagemodel.go
│
├── common/                       # 公共工具包
│   ├── errors/                   # 错误码定义
│   │   └── errors.go
│   ├── middleware/               # 中间件
│   │   └── auth.go               # JWT认证中间件
│   └── utils/
│       ├── jwt.go
│       └── hash.go
│
├── go.mod
├── go.sum
├── main.go
└── Dockerfile
```

---

## 五、Python AI服务结构（ai-service/）

```
ai-service/
├── proto/
│   └── chat_service.proto        # gRPC定义（与Go共享）
│
├── app/
│   ├── __init__.py
│   ├── main.py                   # 服务入口
│   │
│   ├── services/                 # gRPC服务实现
│   │   ├── __init__.py
│   │   └── chat_service.py
│   │
│   ├── core/                     # 核心引擎
│   │   ├── __init__.py
│   │   ├── dialogue_engine.py    # 对话编排引擎
│   │   ├── prompt_builder.py     # Prompt组装
│   │   └── text_splitter.py      # 文本分句器
│   │
│   ├── mcp/                      # MCP技能系统
│   │   ├── __init__.py
│   │   ├── client.py             # MCP Client封装
│   │   ├── registry.py           # 技能注册表
│   │   └── servers/              # 各技能实现
│   │       ├── __init__.py
│   │       ├── weather.py        # 天气技能（观星）
│   │       └── news.py           # 新闻技能（八卦）
│   │
│   ├── tts/                      # TTS适配层
│   │   ├── ___init__.py
│   │   ├── base.py               # 抽象接口
│   │   └── providers/
│   │       ├── __init__.py
│   │       └── volcengine.py
│   │
│   ├── stt/                      # STT适配层
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── providers/
│   │       ├── __init__.py
│   │       └── volcengine.py
│   │
│   ├── llm/                      # LLM适配层
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── providers/
│   │       ├── __init__.py
│   │       └── openai.py
│   │
│   └── utils/
│       ├── __init__.py
│       └── config.py
│
├── config/
│   ├── __init__.py
│   └── settings.py               # 配置管理
│
├── pyproject.toml
└── Dockerfile
```

---

## 六、Git规范

### 6.1 分支策略

```
main          # 主分支，稳定可发布代码
  │
  ├── feature/auth           # 功能分支
  ├── feature/chat           # 功能分支
  ├── feature/voice          # 功能分支
  └── fix/websocket-reconnect # 修复分支
```

**规则：**
- `main` 分支始终保持可运行状态
- 新功能从 `main` 检出 `feature/xxx` 分支
- 完成后合并回 `main`
- 紧急修复用 `fix/xxx` 分支

### 6.2 Commit 规范

```
<type>(<scope>): <subject>

# 示例
feat(chat): 实现流式对话WebSocket连接
feat(mcp): 添加天气查询技能
fix(voice): 修复音频播放队列顺序问题
docs(readme): 更新部署说明
refactor(server): 重构用户认证逻辑
```

**类型说明：**

| 类型 | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | Bug修复 |
| `docs` | 文档更新 |
| `refactor` | 重构 |
| `test` | 测试相关 |
| `chore` | 构建/配置 |

### 6.3 .gitignore

```gitignore
# 依赖
node_modules/
__pycache__/
*.pyc
vendor/

# 构建产物
dist/
build/
*.exe

# 环境配置（敏感信息）
.env
.env.local
*.pem

# IDE
.idea/
.vscode/
*.swp

# 日志
*.log
logs/

# Python (uv)
.venv/
uv.lock

# 数据库文件
*.db
*.sqlite
```

---

## 七、编码规范

### 7.1 前端（Vue 3 + TypeScript）

**命名约定：**

| 类型 | 规范 | 示例 |
|------|------|------|
| 组件文件 | PascalCase | `ChatView.vue` |
| 组合式函数 | camelCase + use前缀 | `useWebSocket.ts` |
| 变量/函数 | camelCase | `sendMessage`, `audioQueue` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT` |
| 类型/接口 | PascalCase | `Message`, `ChatState` |

**代码风格：**
```typescript
// 组合式API风格
export function useWebSocket(url: string) {
  const isConnected = ref(false)
  const connect = () => { /* ... */ }
  return { isConnected, connect }
}
```

### 7.2 后端（Go）

**命名约定：**

| 类型 | 规范 | 示例 |
|------|------|------|
| 包名 | 小写单词 | `handler`, `logic` |
| 文件名 | 小写+下划线 | `chat_ws.go` |
| 结构体 | PascalCase | `ChatService` |
| 函数/方法 | PascalCase（导出）/ camelCase（私有） | `SendMessage` / `parseToken` |
| 常量 | PascalCase或UPPER_SNAKE_CASE | `StatusOK`, `MAX_RETRY` |

**错误处理：**
```go
// 统一错误码
var (
    ErrUserNotFound   = errors.New(1001, "用户不存在")
    ErrInvalidToken   = errors.New(1002, "无效的Token")
)
```

### 7.3 Python AI服务

**命名约定：**

| 类型 | 规范 | 示例 |
|------|------|------|
| 模块/包 | 小写+下划线 | `dialogue_engine.py` |
| 类 | PascalCase | `DialogueEngine` |
| 函数/变量 | snake_case | `process_stream`, `audio_queue` |
| 常量 | UPPER_SNAKE_CASE | `MAX_CONTEXT_LENGTH` |

**代码风格（遵循PEP 8）：**
```python
async def process_message(
    self,
    conversation_id: str,
    content: str
) -> AsyncIterator[ChatResponse]:
    """处理消息并返回流式响应"""
    pass
```

### 7.4 通用原则

- 复杂逻辑必须注释，WebSocket流处理、MCP技能调度等核心逻辑需要详细说明
- TODO格式：`// TODO(username): 描述` 或 `# TODO(username): 描述`
- 不提交调试代码：`console.log`、`fmt.Println`提交前删除

---

## 八、开发流程与脚本

### 8.1 开发环境模式

```
┌─────────────────────────────────────────────┐
│  本地运行（直接在主机执行）                    │
│  ├── web/     → npm run dev                 │
│  ├── server/  → go run main.go              │
│  └── ai-service/ → uv run python -m app.main│
└─────────────────────────────────────────────┘
              ↓ 连接
┌─────────────────────────────────────────────┐
│  Docker运行（基础设施服务）                    │
│  ├── MySQL    → localhost:3306              │
│  ├── Redis    → localhost:6379              │
│  └── Adminer  → localhost:8080              │
└─────────────────────────────────────────────┘
```

### 8.2 Makefile

```makefile
.PHONY: infra infra-down infra-logs init-db proto deps build clean install-uv

# 安装uv（如果未安装）
install-uv:
	@command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | sh

# 启动基础设施（MySQL + Redis）
infra:
	docker-compose -f deploy/docker-compose.infra.yaml up -d
	@echo "基础设施启动完成"
	@echo "MySQL: localhost:3306 (root/123456)"
	@echo "Redis: localhost:6379"
	@echo "Adminer: http://localhost:8080"

# 停止基础设施
infra-down:
	docker-compose -f deploy/docker-compose.infra.yaml down

# 查看基础设施日志
infra-logs:
	docker-compose -f deploy/docker-compose.infra.yaml logs -f

# 初始化数据库
init-db:
	docker exec -i ai-chat-mysql mysql -uroot -p123456 ai_chat < deploy/sql/init.sql
	@echo "数据库初始化完成"

# 生成protobuf
proto:
	./scripts/proto-gen.sh

# 安装依赖
deps: install-uv
	cd web && npm install
	cd server && go mod download
	cd ai-service && uv sync
	@echo "所有依赖安装完成"

# Python相关命令
py-dev:
	cd ai-service && uv run python -m app.main

py-test:
	cd ai-service && uv run pytest

py-lint:
	cd ai-service && uv run ruff check app/

# 构建
build:
	cd web && npm run build
	cd server && go build -o bin/server main.go

# 清理
clean:
	rm -rf web/dist server/bin __pycache__
```

### 8.3 deploy/docker-compose.infra.yaml

```yaml
version: '3.8'

services:
  mysql:
    image: mysql:8.0
    container_name: ai-chat-mysql
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: 123456
      MYSQL_DATABASE: ai_chat
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
      - ./sql/init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    command: --default-authentication-plugin=mysql_native_password

  redis:
    image: redis:7-alpine
    container_name: ai-chat-redis
    restart: unless-stopped
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  adminer:
    image: adminer
    container_name: ai-chat-adminer
    restart: unless-stopped
    ports:
      - "8080:8080"

volumes:
  mysql_data:
  redis_data:
```

### 8.4 scripts/dev.sh

```bash
#!/bin/bash
# 启动本地开发环境

set -e

echo "启动基础设施..."
make infra

echo "等待MySQL就绪..."
sleep 5

echo "启动应用服务..."

# 终端1: 前端
cd web && npm run dev &
PID_WEB=$!

# 终端2: Go后端
cd server && go run main.go &
PID_SERVER=$!

# 终端3: Python AI服务
cd ai-service && uv run python -m app.main &
PID_AI=$!

echo ""
echo "所有服务已启动:"
echo "  前端:      http://localhost:5173"
echo "  后端:      http://localhost:8000"
echo "  Adminer:   http://localhost:8080"
echo ""
echo "按 Ctrl+C 停止所有服务"

trap "kill $PID_WEB $PID_SERVER $PID_AI 2>/dev/null" EXIT
wait
```

### 8.5 scripts/proto-gen.sh

```bash
#!/bin/bash
# 生成Go和Python的gRPC代码

PROTO_DIR="ai-service/proto"
GO_OUT="server/rpc"
PY_OUT="ai-service/app/generated"

mkdir -p $GO_OUT $PY_OUT

protoc --go_out=$GO_OUT --go-grpc_out=$GO_OUT \
       --python_out=$PY_OUT --grpc_python_out=$PY_OUT \
       -I$PROTO_DIR $PROTO_DIR/*.proto

echo "Proto files generated successfully!"
```

### 8.6 典型开发流程

```bash
# 首次设置
make deps          # 安装所有依赖
make infra         # 启动MySQL + Redis

# 日常开发
make infra         # 启动基础设施（如果未运行）
cd web && npm run dev              # 终端1: 前端
cd server && go run main.go        # 终端2: 后端
cd ai-service && uv run python -m app.main # 终端3: AI服务

# 修改proto后
make proto

# 查看数据库
# 浏览器打开 http://localhost:8080 (Adminer)

# 停止基础设施
make infra-down
```

### 8.7 环境变量配置

**web/.env.development**
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

**server/api/etc/config.yaml**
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
  Expire: 604800  # 7天

AiService:
  Host: localhost:50051
```

**ai-service/pyproject.toml**
```toml
[project]
name = "ai-chat-service"
version = "0.1.0"
description = "AI Chat Service with LLM, TTS, STT and MCP"
requires-python = ">=3.11"
dependencies = [
    "grpcio>=1.60.0",
    "grpcio-tools>=1.60.0",
    "protobuf>=4.25.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "openai>=1.10.0",
    "mcp>=0.9.0",
    "httpx>=0.26.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "ruff>=0.1.0",
]
```

---

## 九、生产部署配置

### 9.1 deploy/docker-compose.yaml

```yaml
version: '3.8'

services:
  mysql:
    image: mysql:8.0
    container_name: ai-chat-mysql
    restart: always
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ai_chat
    volumes:
      - mysql_data:/var/lib/mysql
    networks:
      - ai-chat-network
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: ai-chat-redis
    restart: always
    volumes:
      - redis_data:/data
    networks:
      - ai-chat-network

  server:
    build:
      context: ../server
      dockerfile: Dockerfile
    container_name: ai-chat-server
    restart: always
    ports:
      - "8000:8000"
    environment:
      - GIN_MODE=release
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_started
    networks:
      - ai-chat-network

  ai-service:
    build:
      context: ../ai-service
      dockerfile: Dockerfile
    container_name: ai-chat-ai-service
    restart: always
    depends_on:
      - server
    networks:
      - ai-chat-network

  web:
    build:
      context: ../web
      dockerfile: Dockerfile
    container_name: ai-chat-web
    restart: always
    ports:
      - "80:80"
    depends_on:
      - server
    networks:
      - ai-chat-network

networks:
  ai-chat-network:
    driver: bridge

volumes:
  mysql_data:
  redis_data:
```

### 9.2 deploy/.env.example

```env
# MySQL
MYSQL_ROOT_PASSWORD=your_secure_password

# LLM
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://api.openai.com/v1

# TTS/STT
VOLCENGINE_ACCESS_KEY=xxx
VOLCENGINE_SECRET_KEY=xxx

# JWT
JWT_SECRET=your_jwt_secret_here
```

### 9.3 各服务Dockerfile

**server/Dockerfile**
```dockerfile
FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN go build -o server main.go

FROM alpine:latest
RUN apk --no-cache add ca-certificates
WORKDIR /root/
COPY --from=builder /app/server .
COPY api/etc/config.yaml /etc/ai-chat/
EXPOSE 8000
CMD ["./server"]
```

**ai-service/Dockerfile**
```dockerfile
FROM python:3.11-slim
WORKDIR /app

RUN pip install uv

COPY pyproject.toml ./
RUN uv venv && uv sync --no-dev

COPY . .

EXPOSE 50051
CMD ["uv", "run", "python", "-m", "app.main"]
```

**web/Dockerfile**
```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### 9.4 生产部署命令

```bash
# 复制环境变量配置
cp deploy/.env.example deploy/.env
# 编辑 .env 填入真实配置

# 一键部署
docker-compose -f deploy/docker-compose.yaml up -d --build

# 查看状态
docker-compose -f deploy/docker-compose.yaml ps

# 查看日志
docker-compose -f deploy/docker-compose.yaml logs -f
```

---

## 十、设计总结

| 类别 | 选择 |
|------|------|
| **项目结构** | Monorepo单仓库，三服务平铺 |
| **设计方式** | 分层设计，模块为最小执行单位 |
| **Git规范** | main + feature分支，Conventional Commits |
| **前端** | Vue 3 + TypeScript + Pinia + Vite |
| **后端** | Go + Go-Zero，标准分层架构 |
| **AI服务** | Python + uv + gRPC |
| **基础设施** | MySQL + Redis (Docker) |
| **部署** | Docker Compose |

---

## 十一、模块开发顺序与进展追踪

### 11.1 开发原则

```
单个模块完整流程：
┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────┐
│  设计   │ → │  开发   │ → │  测试   │ → │  验证   │
│/brain   │   │/execute │   │  run    │   │  demo   │
└─────────┘   └─────────┘   └─────────┘   └─────────┘
      │
      └─ 完成后进入下一个模块
```

### 11.2 模块依赖与开发顺序

```
Phase 0: 项目初始化（基础设施）
├── 0.1 项目骨架搭建
└── 0.2 基础设施服务 (MySQL/Redis)

Phase 1: 核心用户体系
├── 1.1 server/auth      # 后端认证模块 ← 从这里开始
└── 1.2 web/auth         # 前端登录注册页

Phase 2: 角色系统
├── 2.1 server/character # 后端角色管理
└── 2.2 web/character    # 前端角色大厅

Phase 3: 核心对话流程
├── 3.1 server/conversation   # 后端会话管理
├── 3.2 ai-service/llm        # LLM适配层
├── 3.3 ai-service/dialogue   # 对话编排引擎
├── 3.4 server/ws             # WebSocket通信
└── 3.5 web/chat              # 前端聊天页（文字流）

Phase 4: 语音交互
├── 4.1 ai-service/tts        # TTS适配层
├── 4.2 ai-service/stt        # STT适配层
└── 4.3 web/audio             # 前端音频组件

Phase 5: 技能系统
├── 5.1 ai-service/mcp        # MCP技能引擎
└── 5.2 web/skill             # 前端技能展示

Phase 6: 整合与优化
└── 6.1 全流程联调与部署
```

### 11.3 当前进展

| 阶段 | 模块 | 状态 | 设计文档 |
|------|------|------|----------|
| Phase 0 | 项目初始化 | ✅ 已完成 | [specs/2026-04-05-phase0-init-design.md](superpowers/specs/2026-04-05-phase0-init-design.md) |
| Phase 1 | server/auth | ✅ 已完成 | [modules/auth-module-design.md](../server/docs/modules/auth-module-design.md) |
| Phase 1 | web/auth | ⬜ 未开始 | - |
| Phase 2 | server/character | ⬜ 未开始 | - |
| Phase 2 | web/character | ⬜ 未开始 | - |
| Phase 3 | server/conversation | ⬜ 未开始 | - |
| Phase 3 | ai-service/llm | ⬜ 未开始 | - |
| Phase 3 | ai-service/dialogue | ⬜ 未开始 | - |
| Phase 3 | server/ws | ⬜ 未开始 | - |
| Phase 3 | web/chat | ⬜ 未开始 | - |
| Phase 4 | ai-service/tts | ⬜ 未开始 | - |
| Phase 4 | ai-service/stt | ⬜ 未开始 | - |
| Phase 4 | web/audio | ⬜ 未开始 | - |
| Phase 5 | ai-service/mcp | ⬜ 未开始 | - |
| Phase 5 | web/skill | ⬜ 未开始 | - |
| Phase 6 | 整合优化 | ⬜ 未开始 | - |

**图例：** ⬜ 未开始 | ⏳ 进行中 | ✅ 已完成

---

## 下一步行动

**当前推荐：Phase 0 - 项目初始化**

```
/brainstorming 初始化项目骨架和基础设施
```

这将创建：
- 三个子工程的基础目录结构
- Makefile 和开发脚本
- Docker Compose 基础设施配置
- 数据库初始化脚本
