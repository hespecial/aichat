// src/types/chat.ts

// 会话项（对应后端 ConversationItem）
export interface Conversation {
  id: number
  characterId: number
  characterName: string
  characterAvatar: string
  title: string
  lastMessage: string
  lastMessageTime: string
  createdAt: string
}

// 消息项（对应后端 MessageItem）
export interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  createdAt: string
}

// SSE 流式事件类型
export type SSEEvent =
  | { type: 'chunk'; content: string }
  | { type: 'sentence'; content: string }
  | { type: 'audio'; content: string }
  | { type: 'done'; messageId: number }
  | { type: 'error'; code: number; message: string }

// SSE 回调接口
export interface SSECallbacks {
  onChunk: (content: string) => void
  onSentence: (text: string) => void
  onAudio: (base64: string) => void
  onDone: (messageId: number) => void
  onError: (code: number, message: string) => void
}

// 消息历史响应（对应后端 MessageHistoryResponse）
export interface MessageHistoryResponse {
  messages: Message[]
  hasMore: boolean
}
