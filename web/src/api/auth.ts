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
  return request.post('/v1/auth/login', data).then(res => res.data)
}

// 用户注册
export function register(data: RegisterRequest): Promise<ApiResponse<RegisterResponse>> {
  return request.post('/v1/auth/register', data).then(res => res.data)
}

// 获取用户信息
export function getProfile(): Promise<ApiResponse<UserInfo>> {
  return request.get('/v1/auth/profile').then(res => res.data)
}
