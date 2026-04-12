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

    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch (error: any) {
    errorMessage.value = error.message || '登录失败,请检查用户名和密码'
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
    registerForm.value = {
      username: '',
      password: '',
      confirmPassword: '',
    }
    setTimeout(() => {
      mode.value = 'login'
      successMessage.value = ''
    }, 2000)
  } catch (error: any) {
    errorMessage.value = error.message || '注册失败,请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen flex">
    <!-- 左侧渐变品牌区 -->
    <div class="hidden lg:flex lg:w-1/2 relative overflow-hidden flex-col items-center justify-center px-12"
         style="background: linear-gradient(135deg, #72f5a0, #f5e672, #c472f5, #f572a6);">
      <!-- 装饰圆 -->
      <div class="absolute top-20 left-20 w-48 h-48 bg-white/10 rounded-full blur-2xl"></div>
      <div class="absolute bottom-20 right-20 w-64 h-64 bg-white/10 rounded-full blur-2xl"></div>

      <div class="relative z-10 text-center">
        <div class="inline-flex items-center justify-center w-20 h-20 rounded-full bg-white/20 mb-8">
          <svg class="w-10 h-10 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
          </svg>
        </div>
        <h1 class="text-[5.38rem] font-normal text-white mb-4 leading-none tracking-[-1.72px]">AI Chat</h1>
        <p class="text-xl text-white/90 leading-relaxed font-light tracking-[-0.26px]">与 AI 角色沉浸式对话</p>
      </div>
    </div>

    <!-- 右侧表单区 -->
    <div class="w-full lg:w-1/2 flex items-center justify-center bg-white px-6 py-12">
      <div class="w-full max-w-md">
        <!-- 移动端 Logo -->
        <div class="lg:hidden text-center mb-8">
          <div class="inline-flex items-center justify-center w-14 h-14 rounded-full bg-black mb-4">
            <svg class="w-7 h-7 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
            </svg>
          </div>
          <h1 class="text-2xl font-normal text-black tracking-[-0.96px]">AI Chat</h1>
        </div>

        <!-- Tab 切换 -->
        <div class="flex border-b border-black/10 mb-8">
          <button
            @click="switchMode('login')"
            :class="[
              'flex-1 py-3 text-base transition-all duration-200 border-b-2',
              mode === 'login'
                ? 'text-black font-medium border-black'
                : 'text-black/40 font-light border-transparent hover:text-black/70'
            ]"
          >
            登录
          </button>
          <button
            @click="switchMode('register')"
            :class="[
              'flex-1 py-3 text-base transition-all duration-200 border-b-2',
              mode === 'register'
                ? 'text-black font-medium border-black'
                : 'text-black/40 font-light border-transparent hover:text-black/70'
            ]"
          >
            注册
          </button>
        </div>

        <!-- 成功消息 -->
        <div v-if="successMessage" class="mb-4 p-3 bg-black/5 border border-black/10 rounded-lg">
          <p class="text-black/70 text-sm text-center">{{ successMessage }}</p>
        </div>

        <!-- 错误消息 -->
        <div v-if="errorMessage" class="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p class="text-figma-error text-sm text-center">{{ errorMessage }}</p>
        </div>

        <!-- 登录表单 -->
        <form v-if="mode === 'login'" @submit.prevent="handleLogin" class="space-y-5">
          <div>
            <label for="login-username" class="block text-sm font-medium text-black mb-2">用户名</label>
            <input
              id="login-username"
              v-model="loginForm.username"
              name="username"
              type="text"
              autocomplete="username"
              required
              class="w-full px-4 py-3 bg-white border border-black/10 rounded-lg text-black placeholder-black/30
                     focus:outline-none focus:ring-0 focus:border-black transition-all"
              placeholder="请输入用户名"
            />
          </div>

          <div>
            <label for="login-password" class="block text-sm font-medium text-black mb-2">密码</label>
            <input
              id="login-password"
              v-model="loginForm.password"
              name="password"
              type="password"
              autocomplete="current-password"
              required
              class="w-full px-4 py-3 bg-white border border-black/10 rounded-lg text-black placeholder-black/30
                     focus:outline-none focus:ring-0 focus:border-black transition-all"
              placeholder="请输入密码"
            />
          </div>

          <div class="flex items-center justify-between">
            <label for="remember-me" class="flex items-center cursor-pointer">
              <input
                id="remember-me"
                v-model="loginForm.rememberMe"
                name="rememberMe"
                type="checkbox"
                class="w-4 h-4 rounded border-black/20 text-black focus:ring-0"
              />
              <span class="ml-2 text-sm text-black/50">记住我</span>
            </label>
            <a href="#" class="text-sm text-black/60 hover:text-black transition-colors font-medium underline underline-offset-2">忘记密码?</a>
          </div>

          <button
            type="submit"
            :disabled="loading"
            :class="[
              'w-full py-3 rounded-[50px] font-medium text-base transition-all duration-200',
              loading
                ? 'bg-black/10 text-black/30 cursor-not-allowed'
                : 'bg-black text-white hover:bg-black/80'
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
          <div>
            <label for="register-username" class="block text-sm font-medium text-black mb-2">用户名</label>
            <input
              id="register-username"
              v-model="registerForm.username"
              name="username"
              type="text"
              autocomplete="username"
              required
              class="w-full px-4 py-3 bg-white border border-black/10 rounded-lg text-black placeholder-black/30
                     focus:outline-none focus:ring-0 focus:border-black transition-all"
              :class="{ '!border-figma-error': registerErrors.username }"
              placeholder="3-20 个字符"
            />
            <p v-if="registerErrors.username" class="mt-1 text-xs text-figma-error">{{ registerErrors.username }}</p>
          </div>

          <div>
            <label for="register-password" class="block text-sm font-medium text-black mb-2">密码</label>
            <input
              id="register-password"
              v-model="registerForm.password"
              name="password"
              type="password"
              autocomplete="new-password"
              required
              class="w-full px-4 py-3 bg-white border border-black/10 rounded-lg text-black placeholder-black/30
                     focus:outline-none focus:ring-0 focus:border-black transition-all"
              :class="{ '!border-figma-error': registerErrors.password }"
              placeholder="6-20 个字符"
            />
            <p v-if="registerErrors.password" class="mt-1 text-xs text-figma-error">{{ registerErrors.password }}</p>
          </div>

          <div>
            <label for="register-confirm-password" class="block text-sm font-medium text-black mb-2">确认密码</label>
            <input
              id="register-confirm-password"
              v-model="registerForm.confirmPassword"
              name="confirmPassword"
              type="password"
              autocomplete="new-password"
              required
              class="w-full px-4 py-3 bg-white border border-black/10 rounded-lg text-black placeholder-black/30
                     focus:outline-none focus:ring-0 focus:border-black transition-all"
              :class="{ '!border-figma-error': registerErrors.confirmPassword }"
              placeholder="再次输入密码"
            />
            <p v-if="registerErrors.confirmPassword" class="mt-1 text-xs text-figma-error">{{ registerErrors.confirmPassword }}</p>
          </div>

          <button
            type="submit"
            :disabled="loading"
            :class="[
              'w-full py-3 rounded-[50px] font-medium text-base transition-all duration-200',
              loading
                ? 'bg-black/10 text-black/30 cursor-not-allowed'
                : 'bg-black text-white hover:bg-black/80'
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

        <!-- 底部切换 -->
        <p class="text-center text-black/40 text-sm mt-6">
          {{ mode === 'login' ? '还没有账号?' : '已有账号?' }}
          <button
            @click="switchMode(mode === 'login' ? 'register' : 'login')"
            class="text-black font-medium hover:text-black/70 transition-colors ml-1 underline underline-offset-2"
          >
            {{ mode === 'login' ? '立即注册' : '立即登录' }}
          </button>
        </p>
      </div>
    </div>
  </div>
</template>
