# Phase 3.5 前端聊天 UI 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现前端聊天页面，让用户可以与角色进行流式文字对话。

**Architecture:** 移动端单栏布局，路由使用 `/chat/:characterId`（进入时查找或创建会话）。SSE 流式请求使用 fetch + ReadableStream 手动解析，不引入额外依赖。Pinia store 管理聊天状态，组件化拆分消息气泡、输入框、打字光标、历史会话抽屉。

**Tech Stack:** Vue 3 (Composition API + `<script setup>`) / TypeScript / Pinia / Tailwind 4 / DESIGN.md 黑白主题

---

## 文件结构

### 新建文件

| 文件 | 职责 |
|------|------|
| `src/types/chat.ts` | 聊天相关类型定义（Conversation, Message, SSEEvent） |
| `src/api/conversation.ts` | 会话 CRUD 接口 |
| `src/api/chat.ts` | SSE 流式聊天接口 |
| `src/composables/useSSEStream.ts` | fetch + ReadableStream SSE 解析工具 |
| `src/stores/chat.ts` | 聊天 Pinia store（会话、消息、流式状态） |
| `src/components/MessageBubble.vue` | 消息气泡组件 |
| `src/components/ChatInput.vue` | 输入框 + 发送按钮 |
| `src/components/TypingIndicator.vue` | 流式回复闪烁光标动画 |
| `src/components/ConversationDrawer.vue` | 历史会话底部抽屉 |
| `src/views/chat/ChatView.vue` | 聊天页面主视图 |

### 修改文件

| 文件 | 改动 |
|------|------|
| `src/router/index.ts` | 添加 `/chat/:characterId` 路由 |
| `src/views/character/CharacterListView.vue` | 接入 handleStartChat，跳转聊天页 |
| `web/CLAUDE.md` | 更新 chat 模块进展为已完成 |
| `CLAUDE.md` | 更新整体进展 |

---

## Task 1: TypeScript 类型定义

**Files:**
- Create: `src/types/chat.ts`

- [ ] **Step 1: 创建类型文件**

```typescript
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
  | { type: 'done'; messageId: number }
  | { type: 'error'; code: number; message: string }

// SSE 回调接口
export interface SSECallbacks {
  onChunk: (content: string) => void
  onDone: (messageId: number) => void
  onError: (code: number, message: string) => void
}

// 消息历史响应（对应后端 MessageHistoryResponse）
export interface MessageHistoryResponse {
  messages: Message[]
  hasMore: boolean
}
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/types/chat.ts
git commit -m "feat(web): add chat TypeScript type definitions"
```

---

## Task 2: 会话 API 模块

**Files:**
- Create: `src/api/conversation.ts`

- [ ] **Step 1: 创建会话 API 文件**

```typescript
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
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/api/conversation.ts
git commit -m "feat(web): add conversation API module"
```

---

## Task 3: SSE 流式聊天 API + Composable

**Files:**
- Create: `src/api/chat.ts`
- Create: `src/composables/useSSEStream.ts`

- [ ] **Step 1: 创建 SSE chat API 文件**

```typescript
// src/api/chat.ts
import type { SSECallbacks } from '@/types/chat'

const TOKEN_KEY = 'ai_chat_token'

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

  return fetch(`/api/v1/conversations/${conversationId}/chat`, {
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
```

- [ ] **Step 2: 创建 useSSEStream composable**

```typescript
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
            const fullContent = streamingContent.value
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
```

- [ ] **Step 3: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 4: 提交**

```bash
git add src/api/chat.ts src/composables/useSSEStream.ts
git commit -m "feat(web): add SSE streaming chat API and composable"
```

---

## Task 4: Chat Pinia Store

**Files:**
- Create: `src/stores/chat.ts`

- [ ] **Step 1: 创建 chat store**

```typescript
// src/stores/chat.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  createConversation,
  getConversations,
  getMessages,
  deleteConversation,
} from '@/api/conversation'
import { useSSEStream } from '@/composables/useSSEStream'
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
  const { isStreaming, streamingContent, startStream, cancelStream } = useSSEStream()

  // 当前角色的所有会话（用于抽屉展示）
  const characterConversations = ref<Conversation[]>([])

  // ========== 会话管理 ==========

  /**
   * 加载或创建指定角色的会话
   * 先查已有会话列表，找到该角色的会话则加载最新的，否则创建新会话
   */
  async function loadConversation(charId: number) {
    loading.value = true
    error.value = ''
    characterId.value = charId
    currentConversation.value = null
    messages.value = []

    try {
      // 查找该角色的已有会话
      const res = await getConversations()
      if (res.code === 0 && res.data) {
        const myConvs = res.data.conversations.filter(c => c.characterId === charId)
        characterConversations.value = myConvs

        if (myConvs.length > 0) {
          // 加载最新的会话
          currentConversation.value = myConvs[0]
          await fetchMessages()
        } else {
          // 创建新会话
          await createNewConversation(charId)
        }
      }
    } catch (e: any) {
      error.value = e.message || '加载失败'
    } finally {
      loading.value = false
    }
  }

  /** 创建新会话 */
  async function createNewConversation(charId: number) {
    loading.value = true
    error.value = ''
    try {
      const res = await createConversation(charId)
      if (res.code === 0 && res.data) {
        // 创建成功后重新加载会话列表
        const listRes = await getConversations()
        if (listRes.code === 0 && listRes.data) {
          characterConversations.value = listRes.data.conversations.filter(c => c.characterId === charId)
        }
        // 找到新创建的会话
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

  /** 切换到指定会话 */
  async function switchConversation(conversationId: number) {
    const conv = characterConversations.value.find(c => c.id === conversationId)
    if (!conv) return

    cancelStream()
    currentConversation.value = conv
    messages.value = []
    hasMore.value = false
    await fetchMessages()
  }

  // ========== 消息管理 ==========

  /** 加载消息历史（首次加载） */
  async function fetchMessages() {
    if (!currentConversation.value) return

    loading.value = true
    error.value = ''
    try {
      const res = await getMessages(currentConversation.value.id, 20, 0)
      if (res.code === 0 && res.data) {
        // 后端返回 id DESC（最新在前），前端需要反转为时间正序
        messages.value = [...res.data.messages].reverse()
        hasMore.value = res.data.hasMore
      }
    } catch (e: any) {
      error.value = e.message || '加载消息失败'
    } finally {
      loading.value = false
    }
  }

  /** 加载更多历史消息（向上翻页） */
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

  /** 发送消息并启动 SSE 流式接收 */
  async function sendMessage(content: string): Promise<{ success: boolean; errorMessage?: string }> {
    if (!currentConversation.value || isStreaming.value) {
      return { success: false, errorMessage: '无法发送' }
    }

    // 立即添加用户消息到列表
    const userMessage: Message = {
      id: Date.now(), // 临时 ID，SSE done 后不会用到
      role: 'user',
      content,
      createdAt: new Date().toISOString(),
    }
    messages.value.push(userMessage)

    return new Promise((resolve) => {
      startStream(
        currentConversation.value!.id,
        content,
        // onChunk: 文字追加，由 streamingContent 自动管理
        () => {},
        // onDone: 收到完整回复
        (messageId: number) => {
          const assistantMessage: Message = {
            id: messageId,
            role: 'assistant',
            content: streamingContent.value || '',
            createdAt: new Date().toISOString(),
          }
          // 如果 streamingContent 有内容但还未加入 messages，加入它
          // （streamingContent 在 onDone 触发前已经被 composable 清空，
          //   所以我们在 onChunk 中累积）
          messages.value.push(assistantMessage)
          resolve({ success: true })
        },
        // onError: AI 服务错误
        (code: number, message: string) => {
          resolve({ success: false, errorMessage: message || 'AI 暂时无法回复' })
        }
      )
    })
  }

  // ========== 删除会话 ==========

  /** 删除当前会话 */
  async function removeConversation(): Promise<boolean> {
    if (!currentConversation.value) return false

    try {
      const res = await deleteConversation(currentConversation.value.id)
      if (res.code === 0) {
        // 从列表中移除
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

  /** 离开页面时清理状态 */
  function reset() {
    cancelStream()
    currentConversation.value = null
    messages.value = []
    hasMore.value = false
    characterId.value = null
    characterConversations.value = []
    loading.value = false
    error.value = ''
  }

  return {
    // state
    currentConversation,
    messages,
    hasMore,
    characterId,
    loading,
    error,
    isStreaming,
    streamingContent,
    characterConversations,
    // actions
    loadConversation,
    createNewConversation,
    switchConversation,
    fetchMessages,
    loadMoreMessages,
    sendMessage,
    removeConversation,
    reset,
  }
})
```

- [ ] **Step 2: 修复 sendMessage 中的流式内容累积问题**

`sendMessage` 中的 `onDone` 回调存在一个问题：composable 的 `onDone` 会在内部先清空 `streamingContent`，然后才调用外部回调。因此需要在 composable 中传递完整内容。修改 `useSSEStream.ts` 中 `onDone` 回调签名，在 Task 3 的代码中已做正确处理——`onDone` 触发时 composable 先保存 `fullContent` 再清空 `streamingContent`，但外部 store 的 `onDone` 无法获取到 `fullContent`。

修正方案：让 `sendMessage` 直接追踪流式内容，不依赖 composable 的 `streamingContent`。

更新 `stores/chat.ts` 中 `sendMessage` 的实现：

```typescript
  /** 发送消息并启动 SSE 流式接收 */
  async function sendMessage(content: string): Promise<{ success: boolean; errorMessage?: string }> {
    if (!currentConversation.value || isStreaming.value) {
      return { success: false, errorMessage: '无法发送' }
    }

    // 立即添加用户消息到列表
    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content,
      createdAt: new Date().toISOString(),
    }
    messages.value.push(userMessage)

    // 在 store 层追踪流式内容（与 composable 的 streamingContent 同步）
    let accumulated = ''

    return new Promise((resolve) => {
      startStream(
        currentConversation.value!.id,
        content,
        // onChunk: 累积内容
        (chunk: string) => {
          accumulated += chunk
        },
        // onDone: 收到完整回复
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
        // onError
        (code: number, message: string) => {
          resolve({ success: false, errorMessage: message || 'AI 暂时无法回复' })
        }
      )
    })
  }
```

- [ ] **Step 3: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 4: 提交**

```bash
git add src/stores/chat.ts
git commit -m "feat(web): add chat Pinia store with SSE streaming support"
```

---

## Task 5: MessageBubble 组件

**Files:**
- Create: `src/components/MessageBubble.vue`

- [ ] **Step 1: 创建消息气泡组件**

```vue
<!-- src/components/MessageBubble.vue -->
<script setup lang="ts">
import type { Message } from '@/types/chat'

defineProps<{
  message: Message
  avatarUrl?: string
  isStreaming?: boolean
  streamingText?: string
}>()
</script>

<template>
  <!-- 角色消息（靠左） -->
  <div v-if="message.role === 'assistant'" class="flex items-start gap-3 max-w-[85%]">
    <img
      v-if="avatarUrl"
      :src="avatarUrl"
      alt=""
      class="w-8 h-8 rounded-full object-cover flex-shrink-0 mt-1 ring-1 ring-black/5"
    />
    <div v-else class="w-8 h-8 rounded-full bg-black/5 flex-shrink-0 mt-1" />
    <div
      class="bg-white border border-black/10 rounded-lg rounded-tl-none px-4 py-3 text-sm text-black leading-relaxed whitespace-pre-wrap break-words"
    >
      <template v-if="isStreaming && streamingText">
        {{ streamingText }}<span class="inline-block w-0.5 h-4 bg-black animate-pulse ml-0.5 align-text-bottom" />
      </template>
      <template v-else>
        {{ message.content }}
      </template>
    </div>
  </div>

  <!-- 用户消息（靠右） -->
  <div v-else class="flex items-start gap-3 max-w-[85%] ml-auto flex-row-reverse">
    <div
      class="bg-black text-white rounded-lg rounded-tr-none px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap break-words"
    >
      {{ message.content }}
    </div>
  </div>
</template>
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/components/MessageBubble.vue
git commit -m "feat(web): add MessageBubble component"
```

---

## Task 6: ChatInput 组件

**Files:**
- Create: `src/components/ChatInput.vue`

- [ ] **Step 1: 创建聊天输入组件**

```vue
<!-- src/components/ChatInput.vue -->
<script setup lang="ts">
import { ref, nextTick } from 'vue'

const props = defineProps<{
  disabled?: boolean
}>()

const emit = defineEmits<{
  send: [content: string]
}>()

const inputText = ref('')
const textarea = ref<HTMLTextAreaElement | null>(null)

function autoResize() {
  const el = textarea.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 120) + 'px' // 最多约 4 行
}

function handleInput() {
  autoResize()
}

function handleSend() {
  const text = inputText.value.trim()
  if (!text || props.disabled) return
  emit('send', text)
  inputText.value = ''
  nextTick(() => {
    if (textarea.value) {
      textarea.value.style.height = 'auto'
    }
  })
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}
</script>

<template>
  <div class="border-t border-black/10 bg-white px-4 py-3">
    <div class="flex items-end gap-3 max-w-3xl mx-auto">
      <textarea
        ref="textarea"
        v-model="inputText"
        :disabled="disabled"
        rows="1"
        placeholder="输入消息..."
        class="flex-1 resize-none border border-black/10 rounded-lg px-4 py-2.5 text-sm
               focus:outline-none focus:border-black/30
               disabled:bg-black/3 disabled:text-black/30
               placeholder:text-black/30"
        @input="handleInput"
        @keydown="handleKeydown"
      />
      <button
        :disabled="disabled || !inputText.trim()"
        @click="handleSend"
        class="flex-shrink-0 w-10 h-10 flex items-center justify-center
               bg-black text-white rounded-lg
               disabled:bg-black/10 disabled:cursor-not-allowed
               hover:bg-black/80 transition-colors"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 19V5M5 12l7-7 7 7" />
        </svg>
      </button>
    </div>
  </div>
</template>
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/components/ChatInput.vue
git commit -m "feat(web): add ChatInput component"
```

---

## Task 7: TypingIndicator 组件

**Files:**
- Create: `src/components/TypingIndicator.vue`

- [ ] **Step 1: 创建打字指示器组件**

```vue
<!-- src/components/TypingIndicator.vue -->
<script setup lang="ts">
defineProps<{
  avatarUrl?: string
}>()
</script>

<template>
  <div class="flex items-start gap-3 max-w-[85%]">
    <img
      v-if="avatarUrl"
      :src="avatarUrl"
      alt=""
      class="w-8 h-8 rounded-full object-cover flex-shrink-0 mt-1 ring-1 ring-black/5"
    />
    <div v-else class="w-8 h-8 rounded-full bg-black/5 flex-shrink-0 mt-1" />
    <div
      class="bg-white border border-black/10 rounded-lg rounded-tl-none px-4 py-3 text-sm text-black/40"
    >
      <div class="flex items-center gap-1">
        <span class="w-1.5 h-1.5 bg-black/40 rounded-full animate-bounce" style="animation-delay: 0ms" />
        <span class="w-1.5 h-1.5 bg-black/40 rounded-full animate-bounce" style="animation-delay: 150ms" />
        <span class="w-1.5 h-1.5 bg-black/40 rounded-full animate-bounce" style="animation-delay: 300ms" />
      </div>
    </div>
  </div>
</template>
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/components/TypingIndicator.vue
git commit -m "feat(web): add TypingIndicator component"
```

---

## Task 8: ConversationDrawer 组件

**Files:**
- Create: `src/components/ConversationDrawer.vue`

- [ ] **Step 1: 创建历史会话抽屉组件**

```vue
<!-- src/components/ConversationDrawer.vue -->
<script setup lang="ts">
import type { Conversation } from '@/types/chat'

defineProps<{
  visible: boolean
  conversations: Conversation[]
  currentId: number | null
}>()

const emit = defineEmits<{
  close: []
  select: [id: number]
}>()

function handleBackdropClick(e: MouseEvent) {
  if (e.target === e.currentTarget) {
    emit('close')
  }
}

function formatTime(timeStr: string): string {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  const now = new Date()
  const isToday = date.toDateString() === now.toDateString()
  if (isToday) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}
</script>

<template>
  <Teleport to="body">
    <Transition name="drawer">
      <div
        v-if="visible"
        class="fixed inset-0 z-50 flex items-end justify-center bg-black/30"
        @click="handleBackdropClick"
      >
        <div
          class="w-full max-w-lg bg-white rounded-t-xl max-h-[60vh] flex flex-col"
          @click.stop
        >
          <!-- 标题栏 -->
          <div class="flex items-center justify-between px-5 py-4 border-b border-black/10">
            <h3 class="text-base font-medium text-black">历史会话</h3>
            <button
              @click="emit('close')"
              class="w-8 h-8 flex items-center justify-center rounded-full hover:bg-black/5 text-black/40 transition-colors"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <!-- 会话列表 -->
          <div class="flex-1 overflow-y-auto">
            <button
              v-for="conv in conversations"
              :key="conv.id"
              class="w-full text-left px-5 py-4 border-b border-black/5 hover:bg-black/3 transition-colors"
              :class="{ 'bg-black/5': conv.id === currentId }"
              @click="emit('select', conv.id)"
            >
              <div class="flex items-center justify-between mb-1">
                <span class="text-sm font-medium text-black truncate">{{ conv.title }}</span>
                <span class="text-xs text-black/30 flex-shrink-0 ml-3">{{ formatTime(conv.createdAt) }}</span>
              </div>
              <p class="text-xs text-black/40 truncate">{{ conv.lastMessage || '暂无消息' }}</p>
            </button>

            <div v-if="conversations.length === 0" class="py-12 text-center text-sm text-black/30">
              暂无历史会话
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.drawer-enter-active,
.drawer-leave-active {
  transition: opacity 0.2s ease;
}
.drawer-enter-active > div,
.drawer-leave-active > div {
  transition: transform 0.2s ease;
}
.drawer-enter-from,
.drawer-leave-to {
  opacity: 0;
}
.drawer-enter-from > div,
.drawer-leave-to > div {
  transform: translateY(100%);
}
</style>
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/components/ConversationDrawer.vue
git commit -m "feat(web): add ConversationDrawer component"
```

---

## Task 9: ChatView 主页面

**Files:**
- Create: `src/views/chat/ChatView.vue`

这是最核心的文件，组装所有组件并实现完整的聊天交互逻辑。

- [ ] **Step 1: 创建 ChatView 页面**

```vue
<!-- src/views/chat/ChatView.vue -->
<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useChatStore } from '@/stores/chat'
import { getCharacterDetail } from '@/api/character'
import type { CharacterDetail } from '@/types/character'
import MessageBubble from '@/components/MessageBubble.vue'
import ChatInput from '@/components/ChatInput.vue'
import TypingIndicator from '@/components/TypingIndicator.vue'
import ConversationDrawer from '@/components/ConversationDrawer.vue'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

// 角色信息
const character = ref<CharacterDetail | null>(null)

// UI 状态
const menuOpen = ref(false)
const drawerVisible = ref(false)
const deleteConfirmVisible = ref(false)
const toastMessage = ref('')
const toastVisible = ref(false)

// DOM 引用
const messagesContainer = ref<HTMLDivElement | null>(null)
const isNearBottom = ref(true)

// 显示 toast 提示
function showToast(message: string) {
  toastMessage.value = message
  toastVisible.value = true
  setTimeout(() => {
    toastVisible.value = false
  }, 3000)
}

// 滚动到底部
async function scrollToBottom() {
  await nextTick()
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 检测是否接近底部（用于判断新消息时是否自动滚动）
function checkScrollPosition() {
  const el = messagesContainer.value
  if (!el) return
  const threshold = 100
  isNearBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < threshold
}

// 向上滚动加载更多
async function handleScroll() {
  checkScrollPosition()
  const el = messagesContainer.value
  if (!el || el.scrollTop > 50 || !chatStore.hasMore) return

  const prevHeight = el.scrollHeight
  await chatStore.loadMoreMessages()
  await nextTick()
  // 保持滚动位置不跳动
  el.scrollTop = el.scrollHeight - prevHeight
}

// 监听流式内容变化，自动滚动
watch(
  () => chatStore.streamingContent,
  () => {
    if (isNearBottom.value) {
      scrollToBottom()
    }
  }
)

// 监听新消息，自动滚动
watch(
  () => chatStore.messages.length,
  () => {
    if (isNearBottom.value) {
      scrollToBottom()
    }
  }
)

// 发送消息
async function handleSend(content: string) {
  const result = await chatStore.sendMessage(content)
  if (!result.success && result.errorMessage) {
    showToast(result.errorMessage)
  }
  scrollToBottom()
}

// 加载角色信息
async function loadCharacter(id: number) {
  try {
    const res = await getCharacterDetail(id)
    if (res.code === 0 && res.data) {
      character.value = res.data
    }
  } catch {
    // 角色加载失败不影响聊天
  }
}

// 初始化
onMounted(async () => {
  const charId = Number(route.params.characterId)
  if (!charId) {
    router.replace('/characters')
    return
  }

  await Promise.all([
    loadCharacter(charId),
    chatStore.loadConversation(charId),
  ])

  scrollToBottom()
})

// 清理
onUnmounted(() => {
  chatStore.reset()
})

// 菜单操作
function toggleMenu() {
  menuOpen.value = !menuOpen.value
}

function closeMenu() {
  menuOpen.value = false
}

function showDrawer() {
  drawerVisible.value = true
  closeMenu()
}

async function handleNewConversation() {
  closeMenu()
  if (!chatStore.characterId) return
  await chatStore.createNewConversation(chatStore.characterId)
  scrollToBottom()
}

function confirmDelete() {
  closeMenu()
  deleteConfirmVisible.value = true
}

async function handleDelete() {
  deleteConfirmVisible.value = false
  const success = await chatStore.removeConversation()
  if (success) {
    router.replace('/characters')
  } else {
    showToast('删除失败')
  }
}

function handleDrawerSelect(id: number) {
  drawerVisible.value = false
  chatStore.switchConversation(id)
  scrollToBottom()
}

function goBack() {
  router.push('/characters')
}

// 计算 greeting
const greetingMessage = ref<{ role: 'assistant'; content: string; id: number } | null>(null)
watch(
  () => [chatStore.messages.length, character.value],
  () => {
    if (
      chatStore.messages.length === 0 &&
      character.value?.greeting &&
      !chatStore.isStreaming &&
      !chatStore.loading
    ) {
      greetingMessage.value = {
        role: 'assistant',
        content: character.value.greeting,
        id: -1,
      }
    } else {
      greetingMessage.value = null
    }
  },
  { immediate: true }
)
</script>

<template>
  <div class="flex flex-col h-screen bg-white">
    <!-- 顶栏 -->
    <header class="flex items-center justify-between px-4 h-14 border-b border-black/10 bg-white flex-shrink-0">
      <!-- 左侧：返回 + 角色名 -->
      <div class="flex items-center gap-3">
        <button
          @click="goBack"
          class="w-8 h-8 flex items-center justify-center rounded-full hover:bg-black/5 text-black/60 transition-colors"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <div v-if="character" class="flex items-center gap-2">
          <img
            :src="character.avatar"
            :alt="character.name"
            class="w-8 h-8 rounded-full object-cover ring-1 ring-black/5"
          />
          <span class="text-sm font-medium text-black">{{ character.name }}</span>
        </div>
      </div>

      <!-- 右侧：菜单 -->
      <div class="relative">
        <button
          @click="toggleMenu"
          class="w-8 h-8 flex items-center justify-center rounded-full hover:bg-black/5 text-black/60 transition-colors"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01" />
          </svg>
        </button>

        <!-- 下拉菜单 -->
        <Transition name="menu">
          <div
            v-if="menuOpen"
            class="absolute right-0 top-full mt-1 w-36 bg-white border border-black/10 rounded-lg shadow-lg overflow-hidden z-50"
          >
            <button
              @click="showDrawer"
              class="w-full text-left px-4 py-2.5 text-sm text-black hover:bg-black/5 transition-colors"
            >
              历史会话
            </button>
            <button
              @click="handleNewConversation"
              class="w-full text-left px-4 py-2.5 text-sm text-black hover:bg-black/5 transition-colors"
            >
              新建会话
            </button>
            <button
              @click="confirmDelete"
              class="w-full text-left px-4 py-2.5 text-sm text-figma-error hover:bg-black/5 transition-colors"
            >
              删除会话
            </button>
          </div>
        </Transition>

        <!-- 点击其他区域关闭菜单 -->
        <div v-if="menuOpen" class="fixed inset-0 z-40" @click="closeMenu" />
      </div>
    </header>

    <!-- 消息区域 -->
    <div
      ref="messagesContainer"
      class="flex-1 overflow-y-auto px-4 py-4 space-y-4"
      @scroll="handleScroll"
    >
      <!-- 加载更多指示器 -->
      <div v-if="chatStore.hasMore && chatStore.messages.length > 0" class="flex justify-center py-2">
        <div class="animate-spin rounded-full h-5 w-5 border-2 border-black/20 border-t-transparent" />
      </div>

      <!-- 加载中 -->
      <div v-if="chatStore.loading && chatStore.messages.length === 0" class="flex items-center justify-center h-full">
        <div class="animate-spin rounded-full h-8 w-8 border-2 border-black border-t-transparent" />
      </div>

      <!-- 错误状态 -->
      <div v-else-if="chatStore.error && chatStore.messages.length === 0" class="flex flex-col items-center justify-center h-full">
        <p class="text-figma-error mb-3 text-sm">{{ chatStore.error }}</p>
        <button
          @click="chatStore.loadConversation(chatStore.characterId!)"
          class="px-5 py-2 bg-black text-white text-sm rounded-[50px] hover:bg-black/80 transition-colors"
        >
          重试
        </button>
      </div>

      <!-- 消息列表 -->
      <template v-if="!chatStore.loading || chatStore.messages.length > 0">
        <!-- Greeting 消息 -->
        <MessageBubble
          v-if="greetingMessage"
          :message="greetingMessage"
          :avatar-url="character?.avatar"
        />

        <!-- 历史消息 -->
        <MessageBubble
          v-for="msg in chatStore.messages"
          :key="msg.id"
          :message="msg"
          :avatar-url="character?.avatar"
        />

        <!-- 流式回复中的消息 -->
        <MessageBubble
          v-if="chatStore.isStreaming && chatStore.streamingContent"
          :message="{ id: -2, role: 'assistant', content: '', createdAt: '' }"
          :avatar-url="character?.avatar"
          :is-streaming="true"
          :streaming-text="chatStore.streamingContent"
        />

        <!-- 等待首次响应的指示器 -->
        <TypingIndicator
          v-if="chatStore.isStreaming && !chatStore.streamingContent"
          :avatar-url="character?.avatar"
        />
      </template>
    </div>

    <!-- 输入区域 -->
    <ChatInput :disabled="chatStore.isStreaming" @send="handleSend" />

    <!-- 历史会话抽屉 -->
    <ConversationDrawer
      :visible="drawerVisible"
      :conversations="chatStore.characterConversations"
      :current-id="chatStore.currentConversation?.id ?? null"
      @close="drawerVisible = false"
      @select="handleDrawerSelect"
    />

    <!-- 删除确认弹窗 -->
    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="deleteConfirmVisible"
          class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30"
          @click="deleteConfirmVisible = false"
        >
          <div
            class="w-full max-w-xs bg-white rounded-lg border border-black/5 p-6 shadow-xl"
            @click.stop
          >
            <p class="text-sm text-black mb-5">确定删除这个会话？删除后无法恢复。</p>
            <div class="flex gap-3 justify-end">
              <button
                @click="deleteConfirmVisible = false"
                class="px-4 py-2 text-sm text-black/60 hover:bg-black/5 rounded-lg transition-colors"
              >
                取消
              </button>
              <button
                @click="handleDelete"
                class="px-4 py-2 text-sm bg-figma-error text-white rounded-lg hover:opacity-80 transition-colors"
              >
                删除
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <!-- Toast 提示 -->
    <Teleport to="body">
      <Transition name="toast">
        <div
          v-if="toastVisible"
          class="fixed top-4 left-1/2 -translate-x-1/2 z-50 px-5 py-2.5 bg-black text-white text-sm rounded-lg shadow-lg"
        >
          {{ toastMessage }}
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.menu-enter-active,
.menu-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}
.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.toast-enter-active,
.toast-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translate(-50%, -8px);
}
</style>
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/views/chat/ChatView.vue
git commit -m "feat(web): add ChatView page with SSE streaming"
```

---

## Task 10: 路由配置

**Files:**
- Modify: `src/router/index.ts`

- [ ] **Step 1: 添加聊天路由**

在 `src/router/index.ts` 中添加 `/chat/:characterId` 路由。修改后的完整文件：

```typescript
import { createRouter, createWebHistory, type RouteLocationNormalized } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/characters',
    },
    {
      path: '/characters',
      name: 'characters',
      component: () => import('@/views/character/CharacterListView.vue'),
    },
    {
      path: '/chat/:characterId',
      name: 'chat',
      component: () => import('@/views/chat/ChatView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/auth',
      name: 'auth',
      component: () => import('@/views/auth/AuthView.vue'),
      meta: { guest: true },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

// 路由守卫
router.beforeEach((to: RouteLocationNormalized, _from, next) => {
  const userStore = useUserStore()

  // 需要登录但未登录
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ name: 'auth', query: { redirect: to.fullPath } })
    return
  }

  // 已登录访问登录页，重定向到首页
  if (to.meta.guest && userStore.isLoggedIn) {
    next({ path: '/' })
    return
  }

  next()
})

export default router
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/router/index.ts
git commit -m "feat(web): add chat route with auth guard"
```

---

## Task 11: 角色列表页接入跳转

**Files:**
- Modify: `src/views/character/CharacterListView.vue`

- [ ] **Step 1: 更新 handleStartChat 函数**

修改 `CharacterListView.vue` 中的 `handleStartChat` 函数，从 TODO 改为跳转聊天页。只需修改脚本部分的 `handleStartChat` 函数：

将原来的：
```typescript
function handleStartChat(character: CharacterDetail) {
  // TODO: 跳转到聊天页面
  console.log('开始对话:', character)
  handleModalClose()
}
```

替换为：
```typescript
function handleStartChat(character: CharacterDetail) {
  handleModalClose()
  router.push({ name: 'chat', params: { characterId: character.id } })
}
```

- [ ] **Step 2: 验证类型检查通过**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: 无错误

- [ ] **Step 3: 提交**

```bash
git add src/views/character/CharacterListView.vue
git commit -m "feat(web): wire up character start chat to chat route"
```

---

## Task 12: 端到端验证

**Files:** 无新增/修改

- [ ] **Step 1: 启动前端开发服务器**

Run: `cd /Users/luxiao/project/ai-chat/web && npm run dev`

Expected: Vite 开发服务器启动在 http://localhost:5173

- [ ] **Step 2: 确认后端和 AI 服务运行**

Run: `curl -s http://localhost:8000/api/v1/characters | head -c 200`
Expected: 返回 JSON 角色列表数据

如果后端未运行，先启动：
```bash
cd /Users/luxiao/project/ai-chat/server && go run aichat.go -f etc/aichat.yaml
```

如果 AI 服务未运行：
```bash
cd /Users/luxiao/project/ai-chat/ai-service && uv run python -m app.main
```

- [ ] **Step 3: 手动测试完整流程**

1. 访问 http://localhost:5173 → 自动跳转角色列表页
2. 点击任意角色卡片 → 弹出详情弹窗
3. 点击"开始对话" → 跳转到聊天页，显示角色 greeting 消息
4. 输入消息并发送 → 用户消息立即显示，AI 回复逐字出现
5. 滚动到顶部 → 自动加载更多历史消息
6. 点击菜单 → 历史会话、新建会话、删除会话功能正常
7. 点击返回 → 回到角色列表页

- [ ] **Step 4: 检查类型和构建**

Run: `cd /Users/luxiao/project/ai-chat/web && npm run build`
Expected: 构建成功，无错误

- [ ] **Step 5: 提交最终状态（如有遗漏修复）**

如果有遗漏修复：
```bash
git add -A
git commit -m "fix(web): polish chat UI based on E2E testing"
```

---

## Task 13: 更新文档

**Files:**
- Modify: `web/CLAUDE.md`
- Modify: `CLAUDE.md`

- [ ] **Step 1: 更新 web/CLAUDE.md 模块进展**

将 chat 模块状态从 `⬜ 未开始` 改为 `✅ 已完成`：

```
| chat | ✅ 已完成 | 聊天页面（SSE 流式对话、消息气泡、历史会话抽屉、打字机效果） |
```

- [ ] **Step 2: 更新根 CLAUDE.md 当前进展**

在已完成列表中添加：
```
- [x] Phase 3.5 - 前端聊天 UI
  - [x] 聊天页面（/chat/:characterId 路由）
  - [x] SSE 流式消息接收（fetch + ReadableStream）
  - [x] 消息气泡组件（角色靠左、用户靠右）
  - [x] 打字机效果（逐字追加 + 闪烁光标）
  - [x] 聊天输入组件（自动扩展、Enter 发送）
  - [x] 历史会话抽屉（切换会话）
  - [x] 会话管理（新建/删除/切换）
  - [x] 角色招呼语展示
```

更新状态：
```
**状态：** Phase 3.5 完成，准备进入 Phase 4
**下一步：** Phase 4.1 - AI 服务 TTS 模块
```

- [ ] **Step 3: 提交**

```bash
git add web/CLAUDE.md CLAUDE.md
git commit -m "docs: update progress for Phase 3.5 completion"
```
