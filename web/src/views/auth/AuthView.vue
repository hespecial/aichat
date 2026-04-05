<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import type { AuthMode } from '@/types/auth'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

// 表单模式
const mode = ref<AuthMode>('login')

// 登录表单
const loginForm = ref({
  username: '',
  password: '',
  rememberMe: false,
})

// 注册表单
const registerForm = ref({
  username: '',
  password: '',
  confirmPassword: '',
})

// 状态
const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

// 表单验证
const loginErrors = computed(() => ({
  username: '',
  password: '',
}))

const registerErrors = computed(() => {
  const errors: { username: string; password: string; confirmPassword: string } = {
    username: '',
    password: '',
    confirmPassword: '',
  }

  if (registerForm.value.username && (registerForm.value.username.length < 3 || registerForm.value.username.length > 20)) {
    errors.username = '用户名长度需要在 3-20 个字符之间'
  }

  if (registerForm.value.password && (registerForm.value.password.length < 6 || registerForm.value.password.length > 20)) {
    errors.password = '密码长度需要在 6-20 个字符之间'
  }

  if (registerForm.value.confirmPassword && registerForm.value.password !== registerForm.value.confirmPassword) {
    errors.confirmPassword = '两次输入的密码不一致'
  }

  return errors
})

const isRegisterFormValid = computed(() => {
  return (
    registerForm.value.username.length >= 3 &&
    registerForm.value.username.length <= 20 &&
    registerForm.value.password.length >= 6 &&
    registerForm.value.password.length <= 20 &&
    registerForm.value.password === registerForm.value.confirmPassword
  )
})

// 切换模式
function switchMode(newMode: AuthMode) {
  mode.value = newMode
  errorMessage.value = ''
  successMessage.value = ''
}

// 处理登录
async function handleLogin() {
  if (!loginForm.value.username || !loginForm.value.password) {
    errorMessage.value = '请填写用户名和密码'
    return
  }

  loading.value = true
  errorMessage.value = ''

  try {
    await userStore.login(
      {
        username: loginForm.value.username,
        password: loginForm.value.password,
      },
      loginForm.value.rememberMe
    )

    // 登录成功,跳转到目标页面或首页
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch (error: any) {
    errorMessage.value = error.response?.data?.message || '登录失败,请检查用户名和密码'
  } finally {
    loading.value = false
  }
}

// 处理注册
async function handleRegister() {
  if (!isRegisterFormValid.value) {
    errorMessage.value = '请正确填写所有字段'
    return
  }

  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await userStore.register({
      username: registerForm.value.username,
      password: registerForm.value.password,
    })

    successMessage.value = '注册成功!请登录'
    // 清空注册表单
    registerForm.value = {
      username: '',
      password: '',
      confirmPassword: '',
    }
    // 2秒后切换到登录模式
    setTimeout(() => {
      mode.value = 'login'
      successMessage.value = ''
    }, 2000)
  } catch (error: any) {
    errorMessage.value = error.response?.data?.message || '注册失败,请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 relative overflow-hidden px-4">
    <!-- 装饰性背景元素 -->
    <div class="absolute top-20 left-20 w-64 h-64 bg-blue-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse"></div>
    <div class="absolute top-40 right-20 w-72 h-72 bg-indigo-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse" style="animation-delay: 1s;"></div>
    <div class="absolute bottom-20 left-1/2 w-80 h-80 bg-blue-600 rounded-full mix-blend-multiply filter blur-xl opacity-15 animate-pulse" style="animation-delay: 2s;"></div>

    <!-- 主卡片 -->
    <div class="relative z-10 w-full max-w-md">
      <!-- Logo 和标题 -->
      <div class="text-center mb-8">
        <div class="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-r from-blue-500 to-blue-700 mb-4 shadow-lg">
          <svg class="w-8 h-8 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
          </svg>
        </div>
        <h1 class="text-3xl font-bold text-white mb-2">AI Chat</h1>
        <p class="text-gray-300">与 AI 角色沉浸式对话</p>
      </div>

      <!-- 玻璃态卡片 -->
      <div class="backdrop-blur-xl bg-white/10 rounded-2xl shadow-2xl border border-white/20 overflow-hidden">
        <!-- Tab 切换 -->
        <div class="flex border-b border-white/10">
          <button
            @click="switchMode('login')"
            :class="[
              'flex-1 py-4 text-sm font-medium transition-all duration-300',
              mode === 'login'
                ? 'text-white bg-white/5 border-b-2 border-blue-500'
                : 'text-gray-400 hover:text-gray-200'
            ]"
          >
            登录
          </button>
          <button
            @click="switchMode('register')"
            :class="[
              'flex-1 py-4 text-sm font-medium transition-all duration-300',
              mode === 'register'
                ? 'text-white bg-white/5 border-b-2 border-blue-500'
                : 'text-gray-400 hover:text-gray-200'
            ]"
          >
            注册
          </button>
        </div>

        <!-- 表单区域 -->
        <div class="p-8">
          <!-- 成功消息 -->
          <div v-if="successMessage" class="mb-4 p-3 bg-green-500/20 border border-green-500/30 rounded-lg">
            <p class="text-green-300 text-sm text-center">{{ successMessage }}</p>
          </div>

          <!-- 错误消息 -->
          <div v-if="errorMessage" class="mb-4 p-3 bg-red-500/20 border border-red-500/30 rounded-lg">
            <p class="text-red-300 text-sm text-center">{{ errorMessage }}</p>
          </div>

          <!-- 登录表单 -->
          <form v-if="mode === 'login'" @submit.prevent="handleLogin" class="space-y-5">
            <!-- 用户名 -->
            <div>
              <label for="login-username" class="block text-sm font-medium text-gray-200 mb-2">用户名</label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
                  </svg>
                </div>
                <input
                  id="login-username"
                  v-model="loginForm.username"
                  name="username"
                  type="text"
                  autocomplete="username"
                  required
                  class="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                  placeholder="请输入用户名"
                />
              </div>
            </div>

            <!-- 密码 -->
            <div>
              <label for="login-password" class="block text-sm font-medium text-gray-200 mb-2">密码</label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"></path>
                  </svg>
                </div>
                <input
                  id="login-password"
                  v-model="loginForm.password"
                  name="password"
                  type="password"
                  autocomplete="current-password"
                  required
                  class="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                  placeholder="请输入密码"
                />
              </div>
            </div>

            <!-- 记住我 & 忘记密码 -->
            <div class="flex items-center justify-between">
              <label for="remember-me" class="flex items-center cursor-pointer">
                <input
                  id="remember-me"
                  v-model="loginForm.rememberMe"
                  name="rememberMe"
                  type="checkbox"
                  class="w-4 h-4 rounded border-gray-600 bg-white/5 text-blue-500 focus:ring-blue-500 focus:ring-offset-0"
                />
                <span class="ml-2 text-sm text-gray-300">记住我</span>
              </label>
              <a href="#" class="text-sm text-blue-400 hover:text-blue-300 transition-colors">忘记密码?</a>
            </div>

            <!-- 提交按钮 -->
            <button
              type="submit"
              :disabled="loading"
              :class="[
                'w-full py-3 rounded-lg font-medium text-white transition-all duration-300',
                loading
                  ? 'bg-gray-600 cursor-not-allowed'
                  : 'bg-gradient-to-r from-blue-500 to-blue-700 hover:from-blue-600 hover:to-blue-800 transform hover:scale-[1.02] shadow-lg hover:shadow-blue-500/25'
              ]"
            >
              <span v-if="loading" class="flex items-center justify-center">
                <svg class="animate-spin -ml-1 mr-3 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                登录中...
              </span>
              <span v-else>登录</span>
            </button>
          </form>

          <!-- 注册表单 -->
          <form v-else @submit.prevent="handleRegister" class="space-y-5">
            <!-- 用户名 -->
            <div>
              <label for="register-username" class="block text-sm font-medium text-gray-200 mb-2">用户名</label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
                  </svg>
                </div>
                <input
                  id="register-username"
                  v-model="registerForm.username"
                  name="username"
                  type="text"
                  autocomplete="username"
                  required
                  class="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                  :class="{ 'border-red-500': registerErrors.username }"
                  placeholder="3-20 个字符"
                />
              </div>
              <p v-if="registerErrors.username" class="mt-1 text-xs text-red-400">{{ registerErrors.username }}</p>
            </div>

            <!-- 密码 -->
            <div>
              <label for="register-password" class="block text-sm font-medium text-gray-200 mb-2">密码</label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"></path>
                  </svg>
                </div>
                <input
                  id="register-password"
                  v-model="registerForm.password"
                  name="password"
                  type="password"
                  autocomplete="new-password"
                  required
                  class="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                  :class="{ 'border-red-500': registerErrors.password }"
                  placeholder="6-20 个字符"
                />
              </div>
              <p v-if="registerErrors.password" class="mt-1 text-xs text-red-400">{{ registerErrors.password }}</p>
            </div>

            <!-- 确认密码 -->
            <div>
              <label for="register-confirm-password" class="block text-sm font-medium text-gray-200 mb-2">确认密码</label>
              <div class="relative">
                <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                  <svg class="h-5 w-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path>
                  </svg>
                </div>
                <input
                  id="register-confirm-password"
                  v-model="registerForm.confirmPassword"
                  name="confirmPassword"
                  type="password"
                  autocomplete="new-password"
                  required
                  class="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                  :class="{ 'border-red-500': registerErrors.confirmPassword }"
                  placeholder="再次输入密码"
                />
              </div>
              <p v-if="registerErrors.confirmPassword" class="mt-1 text-xs text-red-400">{{ registerErrors.confirmPassword }}</p>
            </div>

            <!-- 提交按钮 -->
            <button
              type="submit"
              :disabled="loading"
              :class="[
                'w-full py-3 rounded-lg font-medium text-white transition-all duration-300',
                loading
                  ? 'bg-gray-600 cursor-not-allowed'
                  : 'bg-gradient-to-r from-blue-500 to-blue-700 hover:from-blue-600 hover:to-blue-800 transform hover:scale-[1.02] shadow-lg hover:shadow-blue-500/25'
              ]"
            >
              <span v-if="loading" class="flex items-center justify-center">
                <svg class="animate-spin -ml-1 mr-3 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                注册中...
              </span>
              <span v-else>注册</span>
            </button>
          </form>
        </div>
      </div>

      <!-- 底部提示 -->
      <p class="text-center text-gray-400 text-sm mt-6">
        {{ mode === 'login' ? '还没有账号?' : '已有账号?' }}
        <button
          @click="switchMode(mode === 'login' ? 'register' : 'login')"
          class="text-blue-400 hover:text-blue-300 font-medium transition-colors ml-1"
        >
          {{ mode === 'login' ? '立即注册' : '立即登录' }}
        </button>
      </p>
    </div>
  </div>
</template>
