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
