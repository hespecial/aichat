# Phase 1.2 前端登录注册页实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现用户认证的前端界面，包括登录和注册功能，采用科技蓝视觉风格。

**Architecture:** 使用 Vue 3 组合式 API + Pinia 状态管理 + Vue Router 路由 + Tailwind CSS 样式。统一 Auth 页面通过 Tab 切换登录/注册模式，Token 存储在 localStorage。

**Tech Stack:** Vue 3, TypeScript, Pinia, Vue Router, Axios, Tailwind CSS

---

## 文件结构

```
web/src/
├── main.ts                    # 修改: 添加 router
├── App.vue                    # 修改: 添加 router-view
├── views/
│   └── auth/
│       └── AuthView.vue       # 新建: 登录注册页面
├── stores/
│   └── user.ts                # 新建: 用户状态管理
├── api/
│   └── auth.ts                # 新建: 认证 API
├── types/
│   └── auth.ts                # 新建: 类型定义
├── router/
│   └── index.ts               # 新建: 路由配置
└── utils/
    └── request.ts             # 新建: Axios 封装
```

---

## Task 1: 安装和配置 Tailwind CSS

**Files:**
- Modify: `web/package.json`
- Create: `web/tailwind.config.js`
- Create: `web/postcss.config.js`
- Create: `web/src/styles/main.css`

- [ ] **Step 1: 安装 Tailwind CSS 依赖**

```bash
cd web && npm install -D tailwindcss postcss autoprefixer
```

- [ ] **Step 2: 初始化 Tailwind 配置**

```bash
cd web && npx tailwindcss init -p
```

- [ ] **Step 3: 配置 tailwind.config.js**

```javascript
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
```

- [ ] **Step 4: 创建样式入口文件 `web/src/styles/main.css`**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

/* 自定义动画 */
@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.animate-fade-in-up {
  animation: fadeInUp 0.5s ease-out forwards;
}
```

- [ ] **Step 5: 在 main.ts 中引入样式**

修改 `web/src/main.ts`:

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import './styles/main.css'

const app = createApp(App)
app.use(createPinia())
app.mount('#app')
```

- [ ] **Step 6: 验证 Tailwind 工作**

运行开发服务器，确认无报错：

```bash
cd web && npm run dev
```

- [ ] **Step 7: 提交**

```bash
git add web/package.json web/package-lock.json web/tailwind.config.js web/postcss.config.js web/src/styles/main.css web/src/main.ts
git commit -m "feat(web): add Tailwind CSS configuration"
```

---

## Task 2: 创建类型定义

**Files:**
- Create: `web/src/types/auth.ts`

- [ ] **Step 1: 创建 `web/src/types/auth.ts`**

```typescript
// API 响应通用格式
export interface ApiResponse<T = unknown> {
  code: number
  message: string
  data?: T
}

// 用户信息
export interface UserInfo {
  id: number
  username: string
  avatar: string
}

// 登录请求
export interface LoginRequest {
  username: string
  password: string
}

// 登录响应数据
export interface LoginResponse {
  token: string
  expireAt: number
  user: UserInfo
}

// 注册请求
export interface RegisterRequest {
  username: string
  password: string
}

// 注册响应数据
export interface RegisterResponse {
  userId: number
  username: string
}

// 用户状态
export interface UserState {
  token: string | null
  user: UserInfo | null
}

// 表单模式
export type AuthMode = 'login' | 'register'
```

- [ ] **Step 2: 提交**

```bash
git add web/src/types/auth.ts
git commit -m "feat(web): add auth type definitions"
```

---

## Task 3: 创建 Axios 请求封装

**Files:**
- Create: `web/src/utils/request.ts`

- [ ] **Step 1: 创建 `web/src/utils/request.ts`**

```typescript
import axios, { type AxiosInstance, type AxiosResponse } from 'axios'
import type { ApiResponse } from '@/types/auth'

// 创建 axios 实例
const request: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器 - 添加 Token
request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('ai_chat_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器 - 统一处理响应和错误
request.interceptors.response.use(
  (response: AxiosResponse<ApiResponse>) => {
    const { data } = response
    // 业务逻辑成功
    if (data.code === 0) {
      return data as unknown as AxiosResponse
    }
    // 业务逻辑失败，抛出错误
    const error = new Error(data.message || '请求失败') as Error & { code?: number }
    error.code = data.code
    return Promise.reject(error)
  },
  (error) => {
    // HTTP 错误处理
    const message = error.response?.data?.message || error.message || '网络错误'
    const err = new Error(message) as Error & { code?: number }
    err.code = error.response?.data?.code || 1000
    return Promise.reject(err)
  }
)

export default request
```

- [ ] **Step 2: 提交**

```bash
git add web/src/utils/request.ts
git commit -m "feat(web): add axios request wrapper with interceptors"
```

---

## Task 4: 创建认证 API

**Files:**
- Create: `web/src/api/auth.ts`

- [ ] **Step 1: 创建 `web/src/api/auth.ts`**

```typescript
import request from '@/utils/request'
import type {
  ApiResponse,
  LoginRequest,
  LoginResponse,
  RegisterRequest,
  RegisterResponse,
  UserInfo,
} from '@/types/auth'

// 用户登录
export function login(data: LoginRequest): Promise<ApiResponse<LoginResponse>> {
  return request.post('/v1/auth/login', data)
}

// 用户注册
export function register(data: RegisterRequest): Promise<ApiResponse<RegisterResponse>> {
  return request.post('/v1/auth/register', data)
}

// 获取用户信息
export function getProfile(): Promise<ApiResponse<UserInfo>> {
  return request.get('/v1/auth/profile')
}
```

- [ ] **Step 2: 提交**

```bash
git add web/src/api/auth.ts
git commit -m "feat(web): add auth API functions"
```

---

## Task 5: 创建用户状态管理

**Files:**
- Create: `web/src/stores/user.ts`

- [ ] **Step 1: 创建 `web/src/stores/user.ts`**

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as loginApi, register as registerApi, getProfile } from '@/api/auth'
import type { UserInfo, LoginRequest, RegisterRequest } from '@/types/auth'

const TOKEN_KEY = 'ai_chat_token'
const USER_KEY = 'ai_chat_user'

export const useUserStore = defineStore('user', () => {
  // State
  const token = ref<string | null>(localStorage.getItem(TOKEN_KEY))
  const user = ref<UserInfo | null>(null)

  // 初始化时从 localStorage 恢复用户信息
  const storedUser = localStorage.getItem(USER_KEY)
  if (storedUser) {
    try {
      user.value = JSON.parse(storedUser)
    } catch {
      localStorage.removeItem(USER_KEY)
    }
  }

  // Getters
  const isLoggedIn = computed(() => !!token.value)

  // Actions
  async function login(data: LoginRequest, rememberMe: boolean = false): Promise<void> {
    const response = await loginApi(data)
    if (response.data) {
      token.value = response.data.token
      user.value = response.data.user

      // 存储到 localStorage
      localStorage.setItem(TOKEN_KEY, response.data.token)
      localStorage.setItem(USER_KEY, JSON.stringify(response.data.user))

      // 如果选择"记住我"，可以存储更长时间（当前后端 Token 有效期为 7 天）
      if (rememberMe) {
        // 记住我功能：Token 已存储，后续可实现延长逻辑
      }
    }
  }

  async function register(data: RegisterRequest): Promise<void> {
    await registerApi(data)
    // 注册成功后不自动登录，让用户手动登录
  }

  async function fetchProfile(): Promise<void> {
    if (!token.value) return
    try {
      const response = await getProfile()
      if (response.data) {
        user.value = response.data
        localStorage.setItem(USER_KEY, JSON.stringify(response.data))
      }
    } catch {
      // Token 无效或过期，清除状态
      logout()
    }
  }

  function logout(): void {
    token.value = null
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  function initFromStorage(): void {
    const storedToken = localStorage.getItem(TOKEN_KEY)
    const storedUser = localStorage.getItem(USER_KEY)

    if (storedToken && storedUser) {
      token.value = storedToken
      try {
        user.value = JSON.parse(storedUser)
        // 验证 Token 有效性
        fetchProfile()
      } catch {
        logout()
      }
    }
  }

  return {
    token,
    user,
    isLoggedIn,
    login,
    register,
    logout,
    fetchProfile,
    initFromStorage,
  }
})
```

- [ ] **Step 2: 提交**

```bash
git add web/src/stores/user.ts
git commit -m "feat(web): add user store with Pinia"
```

---

## Task 6: 创建路由配置

**Files:**
- Create: `web/src/router/index.ts`
- Modify: `web/src/main.ts`
- Modify: `web/src/App.vue`

- [ ] **Step 1: 创建 `web/src/router/index.ts`**

```typescript
import { createRouter, createWebHistory, type RouteLocationNormalized } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/auth',
      name: 'auth',
      component: () => import('@/views/auth/AuthView.vue'),
      meta: { guest: true },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

// 路由守卫
router.beforeEach((to: RouteLocationNormalized, _from, next) => {
  const userStore = useUserStore()

  // 需要登录但未登录
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ name: 'auth', query: { redirect: to.fullPath } })
    return
  }

  // 已登录访问登录页，重定向到首页
  if (to.meta.guest && userStore.isLoggedIn) {
    next({ name: 'home' })
    return
  }

  next()
})

export default router
```

- [ ] **Step 2: 创建临时首页 `web/src/views/HomeView.vue`**

```vue
<template>
  <div class="min-h-screen bg-gray-100 flex items-center justify-center">
    <div class="text-center">
      <h1 class="text-3xl font-bold text-gray-800 mb-4">AI Chat</h1>
      <p class="text-gray-600 mb-4">欢迎回来, {{ userStore.user?.username }}</p>
      <button
        @click="handleLogout"
        class="px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600"
      >
        退出登录
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

function handleLogout() {
  userStore.logout()
  router.push({ name: 'auth' })
}
</script>
```

- [ ] **Step 3: 修改 `web/src/main.ts` 添加 router**

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import './styles/main.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
```

- [ ] **Step 4: 修改 `web/src/App.vue`**

```vue
<template>
  <RouterView />
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

onMounted(() => {
  // 初始化时恢复登录状态
  userStore.initFromStorage()
})
</script>
```

- [ ] **Step 5: 提交**

```bash
git add web/src/router/index.ts web/src/views/HomeView.vue web/src/main.ts web/src/App.vue
git commit -m "feat(web): add router with auth guards"
```

---

## Task 7: 创建登录注册页面

**Files:**
- Create: `web/src/views/auth/AuthView.vue`

- [ ] **Step 1: 创建 `web/src/views/auth/AuthView.vue`**

```vue
<template>
  <div class="min-h-screen flex items-center justify-center relative overflow-hidden
              bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900">
    <!-- 背景装饰 -->
    <div class="absolute top-[-50px] right-[-50px] w-[300px] h-[300px]
                bg-blue-500/20 rounded-full blur-3xl"></div>
    <div class="absolute bottom-[-80px] left-[-80px] w-[400px] h-[400px]
                bg-indigo-500/20 rounded-full blur-3xl"></div>
    <div class="absolute top-[20%] left-[10%] w-[60px] h-[60px]
                border-2 border-blue-500/30 rotate-45"></div>
    <div class="absolute bottom-[30%] right-[15%] w-[40px] h-[40px]
                border-2 border-indigo-500/30 rounded-full"></div>

    <!-- 主内容 -->
    <div class="flex items-center gap-16 z-10 px-4">
      <!-- 左侧品牌区 -->
      <div class="hidden lg:block text-center text-white">
        <div class="text-6xl mb-4">💬</div>
        <h1 class="text-4xl font-bold mb-3 bg-gradient-to-r from-blue-400 to-purple-400
                   bg-clip-text text-transparent">
          AI Chat
        </h1>
        <p class="text-lg text-white/70 max-w-xs">
          与 AI 角色进行沉浸式对话<br>探索无限可能
        </p>
      </div>

      <!-- 右侧卡片 -->
      <div class="w-full max-w-md animate-fade-in-up">
        <div class="bg-white/95 backdrop-blur-lg rounded-2xl p-8 shadow-2xl">
          <!-- Tab 切换 -->
          <div class="flex bg-gray-100 rounded-lg p-1 mb-6">
            <button
              @click="switchMode('login')"
              :class="[
                'flex-1 py-2.5 rounded-md font-medium transition-all duration-200',
                mode === 'login'
                  ? 'bg-white text-blue-600 shadow-sm'
                  : 'text-gray-500 hover:text-gray-700'
              ]"
            >
              登录
            </button>
            <button
              @click="switchMode('register')"
              :class="[
                'flex-1 py-2.5 rounded-md font-medium transition-all duration-200',
                mode === 'register'
                  ? 'bg-white text-blue-600 shadow-sm'
                  : 'text-gray-500 hover:text-gray-700'
              ]"
            >
              注册
            </button>
          </div>

          <!-- 登录表单 -->
          <form v-if="mode === 'login'" @submit.prevent="handleLogin" class="space-y-4">
            <!-- 用户名 -->
            <div>
              <div class="relative">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">👤</span>
                <input
                  v-model="loginForm.username"
                  type="text"
                  placeholder="用户名"
                  class="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-lg
                         focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20
                         outline-none transition-all"
                />
              </div>
              <p v-if="loginErrors.username" class="text-red-500 text-sm mt-1">
                {{ loginErrors.username }}
              </p>
            </div>

            <!-- 密码 -->
            <div>
              <div class="relative">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">🔒</span>
                <input
                  v-model="loginForm.password"
                  type="password"
                  placeholder="密码"
                  class="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-lg
                         focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20
                         outline-none transition-all"
                />
              </div>
              <p v-if="loginErrors.password" class="text-red-500 text-sm mt-1">
                {{ loginErrors.password }}
              </p>
            </div>

            <!-- 记住我 & 忘记密码 -->
            <div class="flex justify-between items-center text-sm">
              <label class="flex items-center gap-2 text-gray-600 cursor-pointer">
                <input
                  v-model="loginForm.rememberMe"
                  type="checkbox"
                  class="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                记住我
              </label>
              <a href="#" class="text-blue-600 hover:underline" @click.prevent>
                忘记密码？
              </a>
            </div>

            <!-- 错误提示 -->
            <p v-if="loginError" class="text-red-500 text-sm text-center">
              {{ loginError }}
            </p>

            <!-- 登录按钮 -->
            <button
              type="submit"
              :disabled="isLoading"
              class="w-full py-3 bg-gradient-to-r from-blue-500 to-blue-700 text-white
                     font-semibold rounded-lg shadow-lg shadow-blue-500/30
                     hover:shadow-xl hover:shadow-blue-500/40 hover:-translate-y-0.5
                     transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {{ isLoading ? '登录中...' : '登 录' }}
            </button>
          </form>

          <!-- 注册表单 -->
          <form v-else @submit.prevent="handleRegister" class="space-y-4">
            <!-- 用户名 -->
            <div>
              <div class="relative">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">👤</span>
                <input
                  v-model="registerForm.username"
                  type="text"
                  placeholder="用户名 (3-20字符)"
                  class="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-lg
                         focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20
                         outline-none transition-all"
                />
              </div>
              <p v-if="registerErrors.username" class="text-red-500 text-sm mt-1">
                {{ registerErrors.username }}
              </p>
            </div>

            <!-- 密码 -->
            <div>
              <div class="relative">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">🔒</span>
                <input
                  v-model="registerForm.password"
                  type="password"
                  placeholder="密码 (6-20字符)"
                  class="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-lg
                         focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20
                         outline-none transition-all"
                />
              </div>
              <p v-if="registerErrors.password" class="text-red-500 text-sm mt-1">
                {{ registerErrors.password }}
              </p>
            </div>

            <!-- 确认密码 -->
            <div>
              <div class="relative">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">🔒</span>
                <input
                  v-model="registerForm.confirmPassword"
                  type="password"
                  placeholder="确认密码"
                  class="w-full pl-10 pr-4 py-3 border border-gray-200 rounded-lg
                         focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20
                         outline-none transition-all"
                />
              </div>
              <p v-if="registerErrors.confirmPassword" class="text-red-500 text-sm mt-1">
                {{ registerErrors.confirmPassword }}
              </p>
            </div>

            <!-- 错误提示 -->
            <p v-if="registerError" class="text-red-500 text-sm text-center">
              {{ registerError }}
            </p>

            <!-- 成功提示 -->
            <p v-if="registerSuccess" class="text-green-500 text-sm text-center">
              {{ registerSuccess }}
            </p>

            <!-- 注册按钮 -->
            <button
              type="submit"
              :disabled="isLoading"
              class="w-full py-3 bg-gradient-to-r from-blue-500 to-blue-700 text-white
                     font-semibold rounded-lg shadow-lg shadow-blue-500/30
                     hover:shadow-xl hover:shadow-blue-500/40 hover:-translate-y-0.5
                     transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {{ isLoading ? '注册中...' : '注 册' }}
            </button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import type { AuthMode } from '@/types/auth'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

// 当前模式
const mode = ref<AuthMode>('login')
const isLoading = ref(false)

// 登录表单
const loginForm = reactive({
  username: '',
  password: '',
  rememberMe: false,
})
const loginErrors = reactive({
  username: '',
  password: '',
})
const loginError = ref('')

// 注册表单
const registerForm = reactive({
  username: '',
  password: '',
  confirmPassword: '',
})
const registerErrors = reactive({
  username: '',
  password: '',
  confirmPassword: '',
})
const registerError = ref('')
const registerSuccess = ref('')

// 初始化模式
onMounted(() => {
  const queryMode = route.query.mode as AuthMode
  if (queryMode === 'login' || queryMode === 'register') {
    mode.value = queryMode
  }
})

// 切换模式
function switchMode(newMode: AuthMode) {
  mode.value = newMode
  clearErrors()
  // 更新 URL
  router.replace({ query: { mode: newMode } })
}

// 清除错误
function clearErrors() {
  loginErrors.username = ''
  loginErrors.password = ''
  loginError.value = ''
  registerErrors.username = ''
  registerErrors.password = ''
  registerErrors.confirmPassword = ''
  registerError.value = ''
  registerSuccess.value = ''
}

// 验证登录表单
function validateLoginForm(): boolean {
  let valid = true
  clearErrors()

  if (!loginForm.username.trim()) {
    loginErrors.username = '请输入用户名'
    valid = false
  } else if (loginForm.username.length < 3 || loginForm.username.length > 20) {
    loginErrors.username = '用户名长度为 3-20 个字符'
    valid = false
  }

  if (!loginForm.password) {
    loginErrors.password = '请输入密码'
    valid = false
  } else if (loginForm.password.length < 6 || loginForm.password.length > 20) {
    loginErrors.password = '密码长度为 6-20 个字符'
    valid = false
  }

  return valid
}

// 验证注册表单
function validateRegisterForm(): boolean {
  let valid = true
  clearErrors()

  if (!registerForm.username.trim()) {
    registerErrors.username = '请输入用户名'
    valid = false
  } else if (registerForm.username.length < 3 || registerForm.username.length > 20) {
    registerErrors.username = '用户名长度为 3-20 个字符'
    valid = false
  }

  if (!registerForm.password) {
    registerErrors.password = '请输入密码'
    valid = false
  } else if (registerForm.password.length < 6 || registerForm.password.length > 20) {
    registerErrors.password = '密码长度为 6-20 个字符'
    valid = false
  }

  if (!registerForm.confirmPassword) {
    registerErrors.confirmPassword = '请确认密码'
    valid = false
  } else if (registerForm.password !== registerForm.confirmPassword) {
    registerErrors.confirmPassword = '两次输入的密码不一致'
    valid = false
  }

  return valid
}

// 登录
async function handleLogin() {
  if (!validateLoginForm()) return

  isLoading.value = true
  loginError.value = ''

  try {
    await userStore.login(
      { username: loginForm.username, password: loginForm.password },
      loginForm.rememberMe
    )
    // 登录成功，跳转
    const redirect = route.query.redirect as string
    router.push(redirect || '/')
  } catch (error) {
    loginError.value = error instanceof Error ? error.message : '登录失败'
  } finally {
    isLoading.value = false
  }
}

// 注册
async function handleRegister() {
  if (!validateRegisterForm()) return

  isLoading.value = true
  registerError.value = ''
  registerSuccess.value = ''

  try {
    await userStore.register({
      username: registerForm.username,
      password: registerForm.password,
    })
    registerSuccess.value = '注册成功！请登录'
    // 清空表单
    registerForm.username = ''
    registerForm.password = ''
    registerForm.confirmPassword = ''
    // 切换到登录
    setTimeout(() => {
      switchMode('login')
    }, 1500)
  } catch (error) {
    registerError.value = error instanceof Error ? error.message : '注册失败'
  } finally {
    isLoading.value = false
  }
}
</script>
```

- [ ] **Step 2: 提交**

```bash
git add web/src/views/auth/AuthView.vue
git commit -m "feat(web): implement auth page with login and register forms"
```

---

## Task 8: 集成测试

**Files:**
- 无文件修改，执行测试验证

- [ ] **Step 1: 启动后端服务**

```bash
cd server && go run aichat.go -f etc/aichat.yaml
```

- [ ] **Step 2: 启动前端服务**

```bash
cd web && npm run dev
```

- [ ] **Step 3: 手动测试注册流程**

1. 访问 `http://localhost:5173/auth?mode=register`
2. 输入用户名和密码
3. 确认注册成功后自动跳转到登录 Tab

- [ ] **Step 4: 手动测试登录流程**

1. 使用注册的账号登录
2. 确认登录成功后跳转到首页
3. 确认显示用户名

- [ ] **Step 5: 手动测试记住我功能**

1. 勾选"记住我"登录
2. 刷新页面
3. 确认仍然保持登录状态

- [ ] **Step 6: 手动测试登出功能**

1. 在首页点击"退出登录"
2. 确认跳转到登录页

- [ ] **Step 7: 手动测试表单验证**

1. 测试空表单提交
2. 测试用户名/密码长度限制
3. 测试两次密码不一致

- [ ] **Step 8: 提交最终版本**

```bash
git add -A
git commit -m "feat(web): complete Phase 1.2 auth frontend implementation"
```

---

## 验收清单

- [ ] 页面视觉效果符合设计（科技蓝渐变 + 毛玻璃卡片）
- [ ] Tab 切换登录/注册正常
- [ ] 注册成功后自动跳转登录 Tab
- [ ] 登录成功后跳转到首页（或 redirect 参数指定页面）
- [ ] 表单验证正确提示
- [ ] API 错误正确显示（如用户名已存在）
- [ ] 刷新页面保持登录状态
- [ ] 登出后清除状态并跳转到登录页
- [ ] 已登录访问 /auth 自动跳转首页
