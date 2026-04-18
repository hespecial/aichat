# Phase 4.3 前端音频播放 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** In the frontend chat view, auto-play TTS audio received via SSE `audio` events, with a mute toggle and a waveform indicator.

**Architecture:** New `useAudioPlayer` composable manages a queue of base64 MP3 blobs played via `HTMLAudioElement`. The SSE event types are extended to include `sentence` and `audio`. The chat store wires audio events into the player. A new `AudioWaveform` component shows playing state, and `ChatInput` gains a mute button.

**Tech Stack:** Vue 3 Composition API, TypeScript, HTMLAudioElement (native browser API)

---

### Task 1: Create useAudioPlayer composable

**Files:**
- Create: `web/src/composables/useAudioPlayer.ts`

- [ ] **Step 1: Create the composable file**

```typescript
// src/composables/useAudioPlayer.ts
import { ref } from 'vue'

export function useAudioPlayer() {
  const isPlaying = ref(false)
  const isMuted = ref(false)

  const queue: HTMLAudioElement[] = []
  let currentAudio: HTMLAudioElement | null = null

  function releaseAudio(audio: HTMLAudioElement) {
    audio.pause()
    audio.src = ''
    // revoke the blob URL stored as data attribute
    const url = audio.dataset.blobUrl
    if (url) {
      URL.revokeObjectURL(url)
    }
  }

  function playNext() {
    if (queue.length === 0) {
      isPlaying.value = false
      currentAudio = null
      return
    }

    currentAudio = queue.shift()!
    isPlaying.value = true

    currentAudio.onended = () => {
      releaseAudio(currentAudio!)
      playNext()
    }

    currentAudio.onerror = () => {
      console.warn('Audio playback failed, skipping')
      releaseAudio(currentAudio!)
      playNext()
    }

    currentAudio.play().catch(() => {
      console.warn('Audio play() rejected, skipping')
      releaseAudio(currentAudio!)
      playNext()
    })
  }

  function enqueue(base64Audio: string) {
    if (isMuted.value) return

    try {
      const binary = atob(base64Audio)
      const bytes = new Uint8Array(binary.length)
      for (let i = 0; i < binary.length; i++) {
        bytes[i] = binary.charCodeAt(i)
      }
      const blob = new Blob([bytes], { type: 'audio/mp3' })
      const url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      audio.dataset.blobUrl = url
      queue.push(audio)

      if (!currentAudio) {
        playNext()
      }
    } catch (e) {
      console.warn('Failed to decode audio:', e)
    }
  }

  function stop() {
    if (currentAudio) {
      releaseAudio(currentAudio)
      currentAudio = null
    }
    for (const audio of queue) {
      releaseAudio(audio)
    }
    queue.length = 0
    isPlaying.value = false
  }

  function toggleMute() {
    isMuted.value = !isMuted.value
    if (isMuted.value) {
      stop()
    }
  }

  return { isPlaying, isMuted, enqueue, stop, toggleMute }
}
```

- [ ] **Step 2: Verify build passes**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: No errors related to `useAudioPlayer.ts`

- [ ] **Step 3: Commit**

```bash
cd /Users/luxiao/project/ai-chat
git add web/src/composables/useAudioPlayer.ts
git commit -m "feat(web): add useAudioPlayer composable for TTS audio queue playback"
```

---

### Task 2: Extend SSE types and event parsing

**Files:**
- Modify: `web/src/types/chat.ts` (lines 24-34)
- Modify: `web/src/api/chat.ts` (lines 63-73)

- [ ] **Step 1: Update SSE types**

Replace the `SSEEvent` type union and `SSECallbacks` interface in `web/src/types/chat.ts` (lines 24-34) with:

```typescript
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
```

- [ ] **Step 2: Update SSE event parsing**

In `web/src/api/chat.ts`, replace the `switch` block (lines 63-73) with:

```typescript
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
```

- [ ] **Step 3: Verify build passes**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: Errors will appear in `useSSEStream.ts` because `sendChatStream` now requires `onSentence` and `onAudio` in `SSECallbacks`. This is expected — fixed in Task 3.

- [ ] **Step 4: Commit**

```bash
cd /Users/luxiao/project/ai-chat
git add web/src/types/chat.ts web/src/api/chat.ts
git commit -m "feat(web): extend SSE types and parser to handle sentence and audio events"
```

---

### Task 3: Wire audio events through useSSEStream to store

**Files:**
- Modify: `web/src/composables/useSSEStream.ts`
- Modify: `web/src/stores/chat.ts`

- [ ] **Step 1: Update useSSEStream to expose onAudio**

In `web/src/composables/useSSEStream.ts`, update the `startStream` function signature (line 58-64) to add `onSentence` and `onAudio` callbacks:

```typescript
async function startStream(
  conversationId: number,
  content: string,
  onChunk: (text: string) => void,
  onDone: (messageId: number) => void,
  onError: (code: number, message: string) => void,
  onSentence?: (text: string) => void,
  onAudio?: (base64: string) => void
): Promise<void> {
```

Then update the `callbacks` object passed to `sendChatStream` (lines 79-92) to include the new fields:

```typescript
await sendChatStream(
  conversationId,
  content,
  {
    onChunk: (chunk: string) => {
      pendingBuffer += chunk
      onChunk(chunk)
    },
    onDone: (messageId: number) => {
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
```

- [ ] **Step 2: Update chat store to integrate useAudioPlayer**

In `web/src/stores/chat.ts`, make these changes:

Add the import at line 10 (after the existing `useSSEStream` import):

```typescript
import { useAudioPlayer } from '@/composables/useAudioPlayer'
```

Add after the `useSSEStream()` call (line 23):

```typescript
const { isPlaying, isMuted, enqueue, stop: stopAudio, toggleMute } = useAudioPlayer()
```

In the `sendMessage` function, update the `startStream` call (around lines 146-166) to add the new callbacks and call `stopAudio` before streaming:

```typescript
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
```

In `switchConversation` (around line 85), add `stopAudio()` before the existing logic:

```typescript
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
```

In `reset` (around line 190), add `stopAudio()`:

```typescript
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
```

Expose the new refs in the return statement (after line 209):

```typescript
return {
  // ... existing exports ...
  isPlaying,
  isMuted,
  toggleMute,
}
```

- [ ] **Step 3: Verify build passes**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: PASS (no errors)

- [ ] **Step 4: Commit**

```bash
cd /Users/luxiao/project/ai-chat
git add web/src/composables/useSSEStream.ts web/src/stores/chat.ts
git commit -m "feat(web): wire audio events through SSE stream to audio player queue"
```

---

### Task 4: Create AudioWaveform component and mute button

**Files:**
- Create: `web/src/components/AudioWaveform.vue`
- Modify: `web/src/components/ChatInput.vue`
- Modify: `web/src/views/chat/ChatView.vue`

- [ ] **Step 1: Create AudioWaveform component**

Create `web/src/components/AudioWaveform.vue`:

```vue
<!-- src/components/AudioWaveform.vue -->
<script setup lang="ts">
defineProps<{ active: boolean }>()
</script>

<template>
  <div class="audio-waveform" :class="{ active }">
    <span class="bar" />
    <span class="bar" />
    <span class="bar" />
    <span class="bar" />
    <span class="bar" />
  </div>
</template>

<style scoped>
.audio-waveform {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 16px;
}

.bar {
  display: block;
  width: 3px;
  height: 4px;
  background: #000;
  border-radius: 1.5px;
  transition: height 0.2s ease;
}

.active .bar:nth-child(1) {
  animation: waveform-bar 0.6s ease-in-out infinite;
}
.active .bar:nth-child(2) {
  animation: waveform-bar 0.6s ease-in-out 0.1s infinite;
}
.active .bar:nth-child(3) {
  animation: waveform-bar 0.6s ease-in-out 0.2s infinite;
}
.active .bar:nth-child(4) {
  animation: waveform-bar 0.6s ease-in-out 0.3s infinite;
}
.active .bar:nth-child(5) {
  animation: waveform-bar 0.6s ease-in-out 0.15s infinite;
}

@keyframes waveform-bar {
  0%, 100% {
    height: 4px;
  }
  50% {
    height: 16px;
  }
}
</style>
```

- [ ] **Step 2: Add mute button to ChatInput**

In `web/src/components/ChatInput.vue`, update the `<script setup>` section to accept new props and emit:

```vue
<script setup lang="ts">
import { ref, nextTick } from 'vue'

const props = defineProps<{
  disabled?: boolean
  isMuted?: boolean
}>()

const emit = defineEmits<{
  send: [content: string]
  'toggle-mute': []
}>()

const inputText = ref('')
const textarea = ref<HTMLTextAreaElement | null>(null)

function autoResize() {
  const el = textarea.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 120) + 'px'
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
```

Update the `<template>` to add the mute button before the textarea in the flex container (line 49):

```html
<template>
  <div class="border-t border-black/10 bg-white px-4 py-3">
    <div class="flex items-end gap-3 max-w-3xl mx-auto">
      <button
        @click="emit('toggle-mute')"
        class="flex-shrink-0 w-10 h-10 flex items-center justify-center
               rounded-lg border border-black/10
               hover:bg-black/5 transition-colors"
        :title="isMuted ? '开启语音' : '静音'"
      >
        <!-- Speaker on (not muted) -->
        <svg v-if="!isMuted" class="w-5 h-5 text-black" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
          <path d="M15.54 8.46a5 5 0 0 1 0 7.07" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" />
        </svg>
        <!-- Speaker off (muted) -->
        <svg v-else class="w-5 h-5 text-black/30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
          <line x1="23" y1="9" x2="17" y2="15" stroke-linecap="round" stroke-width="2" />
          <line x1="17" y1="9" x2="23" y2="15" stroke-linecap="round" stroke-width="2" />
        </svg>
      </button>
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

- [ ] **Step 3: Update ChatView to wire mute toggle and show waveform**

In `web/src/views/chat/ChatView.vue`, add imports (after line 11):

```typescript
import AudioWaveform from '@/components/AudioWaveform.vue'
```

Update the `<ChatInput>` usage (line 301) to pass the new props and handle the event:

```html
<ChatInput
  :disabled="chatStore.isStreaming"
  :is-muted="chatStore.isMuted"
  @send="handleSend"
  @toggle-mute="chatStore.toggleMute()"
/>
```

Add the waveform indicator next to the streaming `MessageBubble` (after line 291). Show it when both streaming and audio playing are true. Place it below the streaming bubble inside the same flex column area:

```html
<MessageBubble
  v-if="chatStore.isStreaming && chatStore.streamingContent"
  :message="{ id: -2, role: 'assistant' as const, content: '', createdAt: '' }"
  :avatar-url="character?.avatar"
  :is-streaming="true"
  :streaming-text="chatStore.streamingContent"
/>
<div
  v-if="chatStore.isStreaming && chatStore.isPlaying"
  class="flex items-center gap-1.5 pl-11"
>
  <AudioWaveform :active="true" />
  <span class="text-xs text-black/40">播放中</span>
</div>
```

- [ ] **Step 4: Verify build passes**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vue-tsc --noEmit`
Expected: PASS

- [ ] **Step 5: Verify Vite dev build works**

Run: `cd /Users/luxiao/project/ai-chat/web && npx vite build`
Expected: Build succeeds with no errors

- [ ] **Step 6: Commit**

```bash
cd /Users/luxiao/project/ai-chat
git add web/src/components/AudioWaveform.vue web/src/components/ChatInput.vue web/src/views/chat/ChatView.vue
git commit -m "feat(web): add audio waveform indicator and mute button to chat UI"
```

---

### Task 5: End-to-end verification and docs update

**Files:**
- Modify: `CLAUDE.md`
- Modify: `web/CLAUDE.md`

- [ ] **Step 1: Start backend services**

Ensure Go server and ai-service are running:

```bash
cd /Users/luxiao/project/ai-chat/server && go run aichat.go -f etc/aichat.yaml
cd /Users/luxiao/project/ai-chat/ai-service && uv run python -m app.main
```

- [ ] **Step 2: Start frontend dev server**

```bash
cd /Users/luxiao/project/ai-chat/web && npm run dev
```

- [ ] **Step 3: Test the chat flow in browser**

1. Open the chat page for any character (e.g., 李白)
2. Send a message
3. Verify: text appears with typewriter effect (existing behavior)
4. Verify: audio plays automatically when `audio` SSE events arrive
5. Verify: waveform indicator appears during playback
6. Verify: clicking the mute button stops audio and mutes subsequent messages
7. Verify: unmuting restores audio playback on next message
8. Verify: switching conversations stops current audio playback

- [ ] **Step 4: Update CLAUDE.md**

In `CLAUDE.md`, update the Phase 4 section in the progress list. Change:

```
├── 4.3 web/audio
```

To:

```
├── 4.3 web/audio       ✅
```

And add to the completed checklist after Phase 4.2 entries:

```
  - [x] Phase 4.3 - 前端音频播放
    - [x] useAudioPlayer composable（HTMLAudioElement 队列播放）
    - [x] SSE 事件类型扩展（sentence + audio）
    - [x] 音频事件传递链路（api → useSSEStream → store → player）
    - [x] AudioWaveform 波形动画组件
    - [x] ChatInput 静音按钮
    - [x] 自动播放 + 静音切换
```

Update the status line:

```
**状态：** Phase 4.3 完成，准备进入 Phase 5.1
```

Update **下一步** line:

```
**下一步：** Phase 5.1 - AI 服务 MCP 技能集成
```

- [ ] **Step 5: Update web/CLAUDE.md**

In `web/CLAUDE.md`, update the audio module row (line 73):

```
| audio | ✅ 已完成 | 语音播放（SSE audio 自动播放、静音按钮、波形动画） |
```

- [ ] **Step 6: Commit**

```bash
cd /Users/luxiao/project/ai-chat
git add CLAUDE.md web/CLAUDE.md
git commit -m "docs: mark Phase 4.3 complete, update progress tracking"
```
