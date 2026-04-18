<!-- src/components/ChatInput.vue -->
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
