import request from '@/utils/request'
import type { ApiResponse } from '@/types/auth'
import type { CharacterBrief, CharacterDetail } from '@/types/character'

// 获取角色列表
export function getCharacterList(): Promise<ApiResponse<{ characters: CharacterBrief[] }>> {
  return request.get('/v1/characters').then(res => res.data)
}

// 获取角色详情
export function getCharacterDetail(id: number): Promise<ApiResponse<CharacterDetail>> {
  return request.get(`/v1/characters/${id}`).then(res => res.data)
}
