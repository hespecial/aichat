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
