# Phase 1.2 前端登录注册页设计

> 创建时间：2026-04-05

## 概述

实现用户认证的前端界面，包括登录和注册功能，采用科技蓝视觉风格。

## 设计决策

| 决策项 | 选择 | 原因 |
|--------|------|------|
| 页面布局 | Tab 切换模式 | 体验流畅，无需跳转 |
| 视觉风格 | 科技蓝渐变 | 现代感强，符合 AI 产品调性 |
| CSS 方案 | Tailwind CSS | 快速开发，易维护 |
| 路由结构 | `/auth?mode=login\|register` | 统一入口，灵活切换 |
| Token 存储 | localStorage | 实现简单，配合"记住我"功能 |

## 功能范围

### 包含功能

- 用户名/密码登录
- 用户注册（用户名 + 密码 + 确认密码）
- 记住我（延长 Token 有效期）
- 忘记密码链接（仅展示，暂不实现功能）
- 登录状态持久化
- 登录后跳转

### 不包含

- 第三方登录（Google/GitHub）
- 邮箱验证
- 密码找回流程

## 页面设计

### 视觉风格

```
┌─────────────────────────────────────────────────┐
│  深蓝渐变背景 + 装饰性光晕/几何图形              │
│  ┌─────────────┐  ┌───────────────────────────┐  │
│  │             │  │  ┌─────────┬─────────┐    │  │
│  │   品牌      │  │  │  登录   │  注册   │    │  │
│  │   Logo     │  │  └─────────┴─────────┘    │  │
│  │   + 标语   │  │                           │  │
│  │             │  │  👤 用户名               │  │
│  │             │  │  ┌─────────────────────┐ │  │
│  │             │  │  └─────────────────────┘ │  │
│  │             │  │                           │  │
│  │             │  │  🔒 密码                 │  │
│  │             │  │  ┌─────────────────────┐ │  │
│  │             │  │  └─────────────────────┘ │  │
│  │             │  │                           │  │
│  │             │  │  ☑ 记住我    忘记密码？   │  │
│  │             │  │                           │  │
│  │             │  │  ┌─────────────────────┐ │  │
│  │             │  │  │       登 录         │ │  │
│  │             │  │  └─────────────────────┘ │  │
│  └─────────────┘  └───────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

### 配色方案

| 元素 | 颜色 | Tailwind Class |
|------|------|----------------|
| 背景渐变 | 深蓝到黑 | `from-slate-900 via-blue-900 to-slate-900` |
| 光晕装饰 | 蓝色透明 | `bg-blue-500/20` |
| 卡片背景 | 白色毛玻璃 | `bg-white/95 backdrop-blur` |
| 主按钮 | 蓝色渐变 | `bg-gradient-to-r from-blue-500 to-blue-700` |
| Tab 激活 | 白底蓝字 | `bg-white text-blue-600` |
| Tab 未激活 | 灰字 | `text-gray-500` |
| 输入框边框 | 浅灰 | `border-gray-200 focus:border-blue-500` |

### 交互动效

| 元素 | 效果 |
|------|------|
| 卡片 | 页面加载时淡入上浮 |
| 按钮 | 悬浮时轻微上浮 + 阴影增强 |
| 输入框 | 聚焦时边框变蓝 + 轻微发光 |
| Tab 切换 | 平滑过渡 |

## 技术实现

### 文件结构

```
web/src/
├── views/
│   └── auth/
│       └── AuthView.vue       # 登录注册页面
├── stores/
│   └── user.ts                # 用户状态管理
├── api/
│   └── auth.ts                # 认证 API 封装
├── types/
│   └── auth.ts                # 认证相关类型
├── router/
│   └── index.ts               # 路由配置（添加 /auth）
└── utils/
    └── request.ts             # Axios 封装
```

### API 对接

后端接口已实现：

| 接口 | 方法 | 路径 | 请求体 | 响应 |
|------|------|------|--------|------|
| 注册 | POST | `/api/v1/auth/register` | `{username, password}` | `{code, message, data: {userId, username}}` |
| 登录 | POST | `/api/v1/auth/login` | `{username, password}` | `{code, message, data: {token, expireAt, user}}` |
| 用户信息 | GET | `/api/v1/auth/profile` | - (需 JWT Header) | `{code, message, data: {id, username, avatar}}` |

### 状态管理 (Pinia)

```typescript
// stores/user.ts
interface UserState {
  token: string | null
  user: UserInfo | null
  isLoggedIn: boolean
}

// Actions
- login(username, password, rememberMe)
- register(username, password)
- logout()
- fetchProfile()
- initFromStorage()  // 页面刷新时恢复登录状态
```

### 表单验证

| 字段 | 规则 |
|------|------|
| 用户名 | 必填，3-20 字符 |
| 密码 | 必填，6-20 字符 |
| 确认密码 | 必填，需与密码一致 |

### 路由守卫

```typescript
// 需要登录的页面
router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ path: '/auth', query: { redirect: to.fullPath } })
  } else {
    next()
  }
})

// 已登录时访问登录页
if (to.path === '/auth' && userStore.isLoggedIn) {
  next({ path: '/' })
}
```

### Token 管理

```typescript
// 存储策略
const TOKEN_KEY = 'ai_chat_token'
const USER_KEY = 'ai_chat_user'

// 存储
localStorage.setItem(TOKEN_KEY, token)
localStorage.setItem(USER_KEY, JSON.stringify(user))

// 读取
const token = localStorage.getItem(TOKEN_KEY)

// 清除（登出）
localStorage.removeItem(TOKEN_KEY)
localStorage.removeItem(USER_KEY)
```

## 任务清单

1. **基础配置**
   - [ ] 安装 Tailwind CSS
   - [ ] 配置路由 `/auth`
   - [ ] 创建 Axios 请求封装

2. **API 层**
   - [ ] 定义认证类型 `types/auth.ts`
   - [ ] 实现 `api/auth.ts`

3. **状态管理**
   - [ ] 实现 `stores/user.ts`

4. **页面组件**
   - [ ] 创建 `AuthView.vue`
   - [ ] 实现登录表单
   - [ ] 实现注册表单
   - [ ] Tab 切换逻辑
   - [ ] 表单验证
   - [ ] 错误提示

5. **路由守卫**
   - [ ] 登录状态检查
   - [ ] 登录后跳转

6. **测试验证**
   - [ ] 注册流程
   - [ ] 登录流程
   - [ ] 记住我功能
   - [ ] 登出功能
   - [ ] 页面刷新保持登录

## 验收标准

- [ ] 页面视觉效果符合设计
- [ ] 注册成功后自动跳转登录 Tab
- [ ] 登录成功后跳转到首页（或 redirect 参数指定页面）
- [ ] 表单验证正确提示
- [ ] API 错误正确显示（如用户名已存在）
- [ ] 刷新页面保持登录状态
- [ ] 登出后清除状态并跳转到登录页
