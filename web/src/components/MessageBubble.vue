<!-- src/components/MessageBubble.vue -->
<script setup lang="ts">
import type { Message } from '@/types/chat'

defineProps<{
  message: Message
  avatarUrl?: string
  isStreaming?: boolean
  streamingText?: string
  isWaitingForAudio?: boolean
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
        {{ streamingText }}<span v-if="isWaitingForAudio" class="inline-flex gap-0.5 ml-1 align-text-bottom"><span class="waiting-dot" /><span class="waiting-dot" /><span class="waiting-dot" /></span><span v-else class="inline-block w-0.5 h-4 bg-black animate-pulse ml-0.5 align-text-bottom" />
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

<style scoped>
.waiting-dot {
  display: inline-block;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background-color: #000;
  animation: dot-bounce 1.2s infinite ease-in-out;
}
.waiting-dot:nth-child(1) {
  animation-delay: 0s;
}
.waiting-dot:nth-child(2) {
  animation-delay: 0.2s;
}
.waiting-dot:nth-child(3) {
  animation-delay: 0.4s;
}
@keyframes dot-bounce {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.3;
  }
  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}
</style>
