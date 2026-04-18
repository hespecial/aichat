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
    <Transition name="modal">
      <div
        v-if="visible"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30"
        @click="handleBackdropClick"
      >
        <div
          class="w-full max-w-lg h-[70vh] bg-white rounded-lg flex flex-col shadow-lg"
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
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-active > div,
.modal-leave-active > div {
  transition: transform 0.2s ease, opacity 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.modal-enter-from > div,
.modal-leave-to > div {
  transform: scale(0.95);
  opacity: 0;
}
</style>
