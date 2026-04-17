// src/composables/useSSEStream.ts
import { ref } from 'vue'
import { sendChatStream } from '@/api/chat'

export function useSSEStream() {
  const isStreaming = ref(false)
  const streamingContent = ref('')
  let abortController: AbortController | null = null

  async function startStream(
    conversationId: number,
    content: string,
    onChunk: (text: string) => void,
    onDone: (messageId: number) => void,
    onError: (code: number, message: string) => void
  ): Promise<void> {
    abortController = new AbortController()
    isStreaming.value = true
    streamingContent.value = ''

    try {
      await sendChatStream(
        conversationId,
        content,
        {
          onChunk: (chunk: string) => {
            streamingContent.value += chunk
            onChunk(chunk)
          },
          onDone: (messageId: number) => {
            isStreaming.value = false
            streamingContent.value = ''
            onDone(messageId)
          },
          onError: (code: number, message: string) => {
            isStreaming.value = false
            streamingContent.value = ''
            onError(code, message)
          },
        },
        abortController.signal
      )
    } catch (err: any) {
      // AbortError 是用户主动取消，不触发错误回调
      if (err.name !== 'AbortError') {
        isStreaming.value = false
        streamingContent.value = ''
        onError(err.code || 1000, err.message || '网络错误')
      }
    } finally {
      abortController = null
    }
  }

  function cancelStream() {
    if (abortController) {
      abortController.abort()
      abortController = null
    }
    isStreaming.value = false
    streamingContent.value = ''
  }

  return {
    isStreaming,
    streamingContent,
    startStream,
    cancelStream,
  }
}
