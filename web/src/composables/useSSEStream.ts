// src/composables/useSSEStream.ts
import { ref } from 'vue'
import { sendChatStream } from '@/api/chat'

const TYPEWRITER_SPEED = 30 // ms per character

export function useSSEStream() {
  const isStreaming = ref(false)
  const streamingContent = ref('')
  const isWaitingForAudio = ref(false)
  let abortController: AbortController | null = null

  // Sentence-synced typewriter state
  let sentenceQueue: string[] = []   // sentences waiting for audio → typewriter
  let typewriterQueue: string[] = [] // sentences ready to be typed out
  let revealedText = ''              // text fully revealed so far
  let currentSentence = ''           // sentence currently being typed
  let charIndex = 0                  // position within currentSentence
  let typewriterTimer: ReturnType<typeof setInterval> | null = null
  let pendingOnDone: ((messageId: number) => void) | null = null
  let pendingMessageId: number | null = null
  let sseDone = false
  let hasAudio = false

  function advanceTypewriter() {
    if (charIndex < currentSentence.length) {
      charIndex++
      streamingContent.value = revealedText + currentSentence.slice(0, charIndex)
    } else {
      // Finished current sentence
      revealedText += currentSentence
      currentSentence = ''
      charIndex = 0
      streamingContent.value = revealedText

      if (typewriterQueue.length > 0) {
        currentSentence = typewriterQueue.shift()!
        charIndex = 0
        isWaitingForAudio.value = false
      } else {
        // Waiting for next audio chunk — show "..." indicator
        if (hasAudio && (!sseDone || sentenceQueue.length > 0)) {
          isWaitingForAudio.value = true
        }
        checkCompletion()
      }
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

  function checkCompletion() {
    if (sseDone && !currentSentence && typewriterQueue.length === 0 && sentenceQueue.length === 0 && pendingOnDone && pendingMessageId !== null) {
      stopTypewriter()
      isStreaming.value = false
      isWaitingForAudio.value = false
      streamingContent.value = ''
      const done = pendingOnDone
      const id = pendingMessageId
      pendingOnDone = null
      pendingMessageId = null
      sseDone = false
      done(id)
    }
  }

  function resetState() {
    stopTypewriter()
    sentenceQueue = []
    typewriterQueue = []
    revealedText = ''
    currentSentence = ''
    charIndex = 0
    pendingOnDone = null
    pendingMessageId = null
    sseDone = false
    hasAudio = false
    isStreaming.value = false
    streamingContent.value = ''
    isWaitingForAudio.value = false
  }

  async function startStream(
    conversationId: number,
    content: string,
    onChunk: (text: string) => void,
    onDone: (messageId: number) => void,
    onError: (code: number, message: string) => void,
    _onSentence?: (text: string) => void,
    onAudio?: (base64: string) => void
  ): Promise<void> {
    abortController = new AbortController()
    isStreaming.value = true
    streamingContent.value = ''
    sentenceQueue = []
    typewriterQueue = []
    revealedText = ''
    currentSentence = ''
    charIndex = 0
    pendingOnDone = onDone
    pendingMessageId = null
    sseDone = false
    hasAudio = false

    // Buffer for fallback when no audio (TTS disabled)
    let rawBuffer = ''

    try {
      await sendChatStream(
        conversationId,
        content,
        {
          onChunk: (chunk: string) => {
            rawBuffer += chunk
            onChunk(chunk)
          },
          onDone: (messageId: number) => {
            sseDone = true
            pendingMessageId = messageId

            if (!hasAudio) {
              // No audio at all — show all text via typewriter and finish
              typewriterQueue.push(rawBuffer)
              if (!typewriterTimer) {
                if (!currentSentence && typewriterQueue.length > 0) {
                  currentSentence = typewriterQueue.shift()!
                  charIndex = 0
                }
                startTypewriter()
              }
            } else {
              // Audio mode — flush any remaining sentences without audio
              while (sentenceQueue.length > 0) {
                typewriterQueue.push(sentenceQueue.shift()!)
              }
              if (!typewriterTimer && typewriterQueue.length > 0) {
                currentSentence = typewriterQueue.shift()!
                charIndex = 0
                startTypewriter()
              }
              checkCompletion()
            }
          },
          onError: (code: number, message: string) => {
            resetState()
            onError(code, message)
          },
          onSentence: (_text: string) => {
            hasAudio = true
            sentenceQueue.push(_text)
          },
          onAudio: (base64: string) => {
            // Pair audio with the next pending sentence
            const sentenceText = sentenceQueue.shift()
            if (sentenceText) {
              typewriterQueue.push(sentenceText)
              isWaitingForAudio.value = false
              if (!typewriterTimer) {
                // Start typewriter if not running
                if (!currentSentence && typewriterQueue.length > 0) {
                  currentSentence = typewriterQueue.shift()!
                  charIndex = 0
                }
                startTypewriter()
              }
            }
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
    isWaitingForAudio,
    startStream,
    cancelStream,
  }
}
