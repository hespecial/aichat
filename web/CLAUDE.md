# Web 前端子工程指南

> 本文件为 Claude Code 提供前端子工程的上下文。

## 技术栈

| 技术 | 版本 | 说明 |
|------|------|------|
| Vue | 3.x | 前端框架 |
| TypeScript | 5.x | 类型支持 |
| Vite | 5.x | 构建工具 |
| Pinia | 2.x | 状态管理 |
| Vue Router | 4.x | 路由管理 |
| Axios | 1.x | HTTP 客户端 |

## 目录结构

```
web/
├── src/
│   ├── views/           # 页面组件
│   ├── components/      # 业务组件
│   ├── composables/     # 组合式函数
│   ├── api/             # HTTP 请求
│   ├── stores/          # Pinia 状态
│   ├── router/          # 路由配置
│   ├── types/           # TypeScript 类型
│   ├── utils/           # 工具函数
│   └── styles/          # 样式文件
├── public/              # 静态资源
└── index.html           # 入口 HTML
```

## 编码规范

### 命名约定

| 类型 | 规范 | 示例 |
|------|------|------|
| 组件文件 | PascalCase | `ChatView.vue` |
| 组合式函数 | camelCase + use | `useWebSocket.ts` |
| 变量/函数 | camelCase | `sendMessage` |
| 常量 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT` |
| 类型/接口 | PascalCase | `Message`, `ChatState` |

### 代码风格

- 使用组合式 API（Composition API）
- 使用 `<script setup>` 语法
- 避免使用 Options API

## 当前模块进展

| 模块 | 状态 | 说明 |
|------|------|------|
| auth | ✅ 已完成 | 登录注册（科技蓝渐变 UI、表单验证、JWT 持久化） |
| character | ✅ 已完成 | 角色大厅（卡片列表、详情弹窗、API 对接） |
| chat | ⬜ 未开始 | 聊天页面 |
| audio | ⬜ 未开始 | 语音组件 |

## 环境变量

```env
# .env.development
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

## 常用命令

```bash
npm run dev      # 启动开发服务器
npm run build    # 构建生产版本
npm run preview  # 预览生产构建
npm run lint     # 代码检查
npm run type-check  # 类型检查
```
