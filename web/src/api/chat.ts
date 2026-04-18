// src/api/chat.ts
import type { SSECallbacks } from '@/types/chat'

const TOKEN_KEY = 'ai_chat_token'

// SSE 流式请求直连后端，绕过 Vite 代理缓冲
const SSE_BASE = import.meta.env.VITE_API_BASE_URL || ''

/**
 * 发送聊天消息并通过 SSE 流式接收 AI 回复
 * 使用 fetch + ReadableStream 解析 SSE 事件
 */
export function sendChatStream(
  conversationId: number,
  content: string,
  callbacks: SSECallbacks,
  signal?: AbortSignal
): Promise<void> {
  const token = localStorage.getItem(TOKEN_KEY)

  return fetch(`${SSE_BASE}/api/v1/conversations/${conversationId}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ content }),
    signal,
  }).then(async (response) => {
    if (!response.ok) {
      // SSE 尚未建立时的错误（认证失败、会话不存在等）
      const errorData = await response.json().catch(() => null)
      const message = errorData?.message || `请求失败 (${response.status})`
      const code = errorData?.code || 1000
      throw Object.assign(new Error(message), { code })
    }

    const reader = response.body?.getReader()
    if (!reader) {
      throw new Error('ReadableStream not supported')
    }

    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })

      // 按行解析 SSE 事件：每条事件以 \n\n 分隔
      const parts = buffer.split('\n\n')
      buffer = parts.pop() || '' // 最后一段可能不完整，留在 buffer 中

      for (const part of parts) {
        const lines = part.split('\n')
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6)
            try {
              const event = JSON.parse(jsonStr)
              switch (event.type) {
                case 'chunk':
                  callbacks.onChunk(event.content)
                  break
                case 'sentence':
                  callbacks.onSentence(event.content)
                  break
                case 'audio':
                  callbacks.onAudio(event.content)
                  break
                case 'done':
                  callbacks.onDone(event.messageId)
                  break
                case 'error':
                  callbacks.onError(event.code, event.message)
                  break
              }
            } catch {
              // 忽略解析失败的行
            }
          }
        }
      }
    }
  })
}
