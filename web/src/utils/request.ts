import axios, { type AxiosInstance, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios'
import type { ApiResponse } from '@/types/auth'

// Token 存储 key
const TOKEN_KEY = 'ai_chat_token'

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
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem(TOKEN_KEY)
    if (token && config.headers) {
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
      return response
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
