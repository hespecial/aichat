# Phase 0 设计：项目初始化（最小可用骨架）

**版本:** V1.0
**日期:** 2026-04-05
**状态:** 已批准

---

## 一、设计目标

创建项目的最小可用骨架，包括：
- 三个子工程的基础目录结构和配置文件
- 基础设施 Docker Compose 配置
- 开发脚本和 Makefile
- 子工程 CLAUDE.md 模板

## 二、设计原则

- **最小可用**：只创建必要的目录和配置文件，不包含业务代码模板
- **渐进式**：后续按模块实际需要再补充结构
- **开箱即用**：基础设施一键启动

## 三、目录结构

```
ai-chat/
├── web/                          # 前端项目
│   ├── CLAUDE.md
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   ├── .env.development
│   └── src/
│       ├── main.ts
│       ├── App.vue
│       └── vite-env.d.ts
│
├── server/                       # 后端服务
│   ├── CLAUDE.md
│   ├── go.mod
│   ├── main.go
│   └── api/etc/config.yaml
│
├── ai-service/                   # AI服务
│   ├── CLAUDE.md
│   ├── pyproject.toml
│   └── app/
│       ├── __init__.py
│       └── main.py
│
├── deploy/
│   ├── docker-compose.infra.yaml
│   └── sql/
│       └── init.sql
│
├── scripts/
│   ├── dev.sh
│   └── proto-gen.sh
│
├── .gitignore
├── .editorconfig
├── Makefile
└── README.md
```

## 四、文件说明

### 4.1 前端 (web/)

| 文件 | 作用 |
|------|------|
| `package.json` | Vue 3 + Vite + TypeScript + Pinia 依赖 |
| `vite.config.ts` | Vite 配置，开发服务器代理 |
| `tsconfig.json` | TypeScript 配置 |
| `index.html` | 入口 HTML |
| `.env.development` | 开发环境变量（API地址） |
| `src/main.ts` | 应用入口 |
| `src/App.vue` | 根组件 |
| `src/vite-env.d.ts` | Vite 类型声明 |

### 4.2 后端 (server/)

| 文件 | 作用 |
|------|------|
| `go.mod` | Go 模块定义，go-zero 依赖 |
| `main.go` | 入口文件（空） |
| `api/etc/config.yaml` | 数据库、Redis、JWT 配置 |

### 4.3 AI服务 (ai-service/)

| 文件 | 作用 |
|------|------|
| `pyproject.toml` | uv 依赖声明 |
| `app/main.py` | 入口文件（空） |

### 4.4 部署配置 (deploy/)

| 文件 | 作用 |
|------|------|
| `docker-compose.infra.yaml` | MySQL 8.0 + Redis 7 + Adminer |
| `sql/init.sql` | 用户表、角色表、会话表、消息表 |

### 4.5 开发脚本 (scripts/)

| 文件 | 作用 |
|------|------|
| `dev.sh` | 一键启动所有服务 |
| `proto-gen.sh` | 生成 gRPC 代码 |

### 4.6 根目录

| 文件 | 作用 |
|------|------|
| `Makefile` | 常用命令入口 |
| `.gitignore` | Git 忽略规则 |
| `.editorconfig` | 编辑器配置 |
| `README.md` | 项目说明 |

## 五、数据库初始化脚本

```sql
-- 用户表
CREATE TABLE users (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    nickname VARCHAR(50),
    avatar VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 角色表
CREATE TABLE characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,
    description TEXT,
    avatar VARCHAR(255),
    system_prompt TEXT,
    skills JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 会话表
CREATE TABLE conversations (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    user_id BIGINT NOT NULL,
    character_id BIGINT NOT NULL,
    title VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (character_id) REFERENCES characters(id)
);

-- 消息表
CREATE TABLE messages (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    conversation_id BIGINT NOT NULL,
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    skill_data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

-- 索引
CREATE INDEX idx_conversations_user ON conversations(user_id);
CREATE INDEX idx_messages_conversation ON messages(conversation_id);
```

## 六、子工程 CLAUDE.md 模板

每个子工程的 CLAUDE.md 包含：
- 技术栈和依赖
- 目录结构说明
- 编码规范
- 当前模块进展
- 关键配置和环境变量
- 常用命令

## 七、不包含的内容

- ❌ 业务代码模板
- ❌ 组件/路由/状态管理文件
- ❌ proto 文件
- ❌ Dockerfile

## 八、验证标准

Phase 0 完成后，应能：
1. `make infra` 启动 MySQL + Redis + Adminer
2. `make deps` 安装所有依赖
3. `cd web && npm run dev` 启动前端开发服务器
4. `cd server && go run main.go` 启动后端（空服务）
5. `cd ai-service && uv run python -m app.main` 启动 AI 服务（空服务）
