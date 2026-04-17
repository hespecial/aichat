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
