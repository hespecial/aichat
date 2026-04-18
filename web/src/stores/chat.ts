// src/stores/chat.ts
import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
  createConversation,
  getConversations,
  getMessages,
  deleteConversation,
} from '@/api/conversation'
import { useSSEStream } from '@/composables/useSSEStream'
import { useAudioPlayer } from '@/composables/useAudioPlayer'
import type { Conversation, Message } from '@/types/chat'

export const useChatStore = defineStore('chat', () => {
  // 会话状态
  const currentConversation = ref<Conversation | null>(null)
  const messages = ref<Message[]>([])
  const hasMore = ref(false)
  const characterId = ref<number | null>(null)
  const loading = ref(false)
  const error = ref('')

  // SSE 流式状态（通过 composable）
  const { isStreaming, streamingContent, isWaitingForAudio, startStream, cancelStream } = useSSEStream()

  // 音频播放状态（通过 composable）
  const { isPlaying, isMuted, enqueue, stop: stopAudio, toggleMute } = useAudioPlayer()

  // 当前角色的所有会话（用于抽屉展示）
  const characterConversations = ref<Conversation[]>([])

  // ========== 会话管理 ==========

  async function loadConversation(charId: number) {
    loading.value = true
    error.value = ''
    characterId.value = charId
    currentConversation.value = null
    messages.value = []

    try {
      const res = await getConversations()
      if (res.code === 0 && res.data) {
        const myConvs = res.data.conversations.filter(c => c.characterId === charId)
        characterConversations.value = myConvs

        if (myConvs.length > 0) {
          currentConversation.value = myConvs[0]
          await fetchMessages()
        } else {
          await createNewConversation(charId)
        }
      }
    } catch (e: any) {
      error.value = e.message || '加载失败'
    } finally {
      loading.value = false
    }
  }

  async function createNewConversation(charId: number) {
    loading.value = true
    error.value = ''
    try {
      const res = await createConversation(charId)
      if (res.code === 0 && res.data) {
        const listRes = await getConversations()
        if (listRes.code === 0 && listRes.data) {
          characterConversations.value = listRes.data.conversations.filter(c => c.characterId === charId)
        }
        const conv = characterConversations.value.find(c => c.id === res.data!.id)
        if (conv) {
          currentConversation.value = conv
          messages.value = []
          hasMore.value = false
        }
      }
    } catch (e: any) {
      error.value = e.message || '创建会话失败'
    } finally {
      loading.value = false
    }
  }

  async function switchConversation(conversationId: number) {
    const conv = characterConversations.value.find(c => c.id === conversationId)
    if (!conv) return

    cancelStream()
    stopAudio()
    currentConversation.value = conv
    messages.value = []
    hasMore.value = false
    await fetchMessages()
  }

  // ========== 消息管理 ==========

  async function fetchMessages() {
    if (!currentConversation.value) return

    loading.value = true
    error.value = ''
    try {
      const res = await getMessages(currentConversation.value.id, 20, 0)
      if (res.code === 0 && res.data) {
        messages.value = [...res.data.messages].reverse()
        hasMore.value = res.data.hasMore
      }
    } catch (e: any) {
      error.value = e.message || '加载消息失败'
    } finally {
      loading.value = false
    }
  }

  async function loadMoreMessages() {
    if (!currentConversation.value || !hasMore.value || messages.value.length === 0) return

    const oldestId = messages.value[0].id
    try {
      const res = await getMessages(currentConversation.value.id, 20, oldestId)
      if (res.code === 0 && res.data) {
        const olderMessages = [...res.data.messages].reverse()
        messages.value = [...olderMessages, ...messages.value]
        hasMore.value = res.data.hasMore
      }
    } catch (e: any) {
      error.value = e.message || '加载更多消息失败'
    }
  }

  // ========== 发送消息 ==========

  async function sendMessage(content: string): Promise<{ success: boolean; errorMessage?: string }> {
    if (!currentConversation.value || isStreaming.value) {
      return { success: false, errorMessage: '无法发送' }
    }

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content,
      createdAt: new Date().toISOString(),
    }
    messages.value.push(userMessage)

    let accumulated = ''

    return new Promise((resolve) => {
      startStream(
        currentConversation.value!.id,
        content,
        (chunk: string) => {
          accumulated += chunk
        },
        (messageId: number) => {
          const assistantMessage: Message = {
            id: messageId,
            role: 'assistant',
            content: accumulated,
            createdAt: new Date().toISOString(),
          }
          messages.value.push(assistantMessage)
          resolve({ success: true })
        },
        (_code: number, message: string) => {
          resolve({ success: false, errorMessage: message || 'AI 暂时无法回复' })
        },
        undefined, // onSentence - unused
        (base64: string) => {
          if (!isMuted.value) enqueue(base64)
        }
      )
    })
  }

  // ========== 删除会话 ==========

  async function removeConversation(): Promise<boolean> {
    if (!currentConversation.value) return false

    try {
      const res = await deleteConversation(currentConversation.value.id)
      if (res.code === 0) {
        characterConversations.value = characterConversations.value.filter(
          c => c.id !== currentConversation.value!.id
        )
        return true
      }
      return false
    } catch {
      return false
    }
  }

  // ========== 清理 ==========

  function reset() {
    cancelStream()
    stopAudio()
    currentConversation.value = null
    messages.value = []
    hasMore.value = false
    characterId.value = null
    characterConversations.value = []
    loading.value = false
    error.value = ''
  }

  return {
    currentConversation,
    messages,
    hasMore,
    characterId,
    loading,
    error,
    isStreaming,
    streamingContent,
    isWaitingForAudio,
    characterConversations,
    loadConversation,
    createNewConversation,
    switchConversation,
    fetchMessages,
    loadMoreMessages,
    sendMessage,
    removeConversation,
    reset,
    isPlaying,
    isMuted,
    toggleMute,
  }
})
