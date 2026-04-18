// src/composables/useSSEStream.ts
import { ref } from 'vue'
import { sendChatStream } from '@/api/chat'

const TYPEWRITER_SPEED = 30 // ms per character

export function useSSEStream() {
  const isStreaming = ref(false)
  const streamingContent = ref('')
  let abortController: AbortController | null = null

  // Typewriter state
  let pendingBuffer = ''
  let displayIndex = 0
  let typewriterTimer: ReturnType<typeof setInterval> | null = null
  let pendingOnDone: ((messageId: number) => void) | null = null
  let pendingMessageId: number | null = null

  function advanceTypewriter() {
    if (displayIndex < pendingBuffer.length) {
      displayIndex++
      streamingContent.value = pendingBuffer.slice(0, displayIndex)
    } else if (pendingOnDone && pendingMessageId !== null) {
      // All text revealed and SSE finished
      stopTypewriter()
      isStreaming.value = false
      streamingContent.value = ''
      const done = pendingOnDone
      const id = pendingMessageId
      pendingOnDone = null
      pendingMessageId = null
      done(id)
    }
  }

  function startTypewriter() {
    if (typewriterTimer) return
    typewriterTimer = setInterval(advanceTypewriter, TYPEWRITER_SPEED)
  }

  function stopTypewriter() {
    if (typewriterTimer) {
      clearInterval(typewriterTimer)
      typewriterTimer = null
    }
  }

  function resetState() {
    stopTypewriter()
    pendingBuffer = ''
    displayIndex = 0
    pendingOnDone = null
    pendingMessageId = null
    isStreaming.value = false
    streamingContent.value = ''
  }

  async function startStream(
    conversationId: number,
    content: string,
    onChunk: (text: string) => void,
    onDone: (messageId: number) => void,
    onError: (code: number, message: string) => void,
    onSentence?: (text: string) => void,
    onAudio?: (base64: string) => void
  ): Promise<void> {
    abortController = new AbortController()
    isStreaming.value = true
    streamingContent.value = ''
    pendingBuffer = ''
    displayIndex = 0
    pendingOnDone = onDone
    pendingMessageId = null

    startTypewriter()

    try {
      await sendChatStream(
        conversationId,
        content,
        {
          onChunk: (chunk: string) => {
            pendingBuffer += chunk
            onChunk(chunk)
          },
          onDone: (messageId: number) => {
            // SSE finished — mark it, let typewriter finish before firing onDone
            pendingMessageId = messageId
          },
          onError: (code: number, message: string) => {
            resetState()
            onError(code, message)
          },
          onSentence: (text: string) => {
            onSentence?.(text)
          },
          onAudio: (base64: string) => {
            onAudio?.(base64)
          },
        },
        abortController.signal
      )
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        resetState()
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
    resetState()
  }

  return {
    isStreaming,
    streamingContent,
    startStream,
    cancelStream,
  }
}
