// src/api/conversation.ts
import request from '@/utils/request'
import type { ApiResponse } from '@/types/auth'
import type { Conversation, MessageHistoryResponse } from '@/types/chat'

// 创建会话
export function createConversation(characterId: number): Promise<ApiResponse<{
  id: number
  characterId: number
  title: string
  createdAt: string
}>> {
  return request.post('/v1/conversations', { characterId }).then(res => res.data)
}

// 获取会话列表
export function getConversations(): Promise<ApiResponse<{ conversations: Conversation[] }>> {
  return request.get('/v1/conversations').then(res => res.data)
}

// 获取消息历史（游标分页）
export function getMessages(
  conversationId: number,
  limit: number = 20,
  beforeId: number = 0
): Promise<ApiResponse<MessageHistoryResponse>> {
  return request.get(`/v1/conversations/${conversationId}/messages`, {
    params: { limit, beforeId }
  }).then(res => res.data)
}

// 删除会话
export function deleteConversation(conversationId: number): Promise<ApiResponse<null>> {
  return request.delete(`/v1/conversations/${conversationId}`).then(res => res.data)
}
