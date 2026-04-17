import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as loginApi, register as registerApi, getProfile } from '@/api/auth'
import type { LoginRequest, RegisterRequest, UserInfo } from '@/types/auth'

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
  async function login(data: LoginRequest, _rememberMe: boolean = false): Promise<void> {
    const response = await loginApi(data)
    if (response.data) {
      token.value = response.data.token
      user.value = response.data.user

      // 存储到 localStorage
      localStorage.setItem(TOKEN_KEY, response.data.token)
      localStorage.setItem(USER_KEY, JSON.stringify(response.data.user))
    }
  }

  async function register(data: RegisterRequest): Promise<void> {
    await registerApi(data)
    // 注册成功后不自动登录,让用户手动登录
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
      // Token 无效或过期,清除状态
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
