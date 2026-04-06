<script setup lang="ts">
import type { CharacterBrief } from '@/types/character'

defineProps<{
  character: CharacterBrief
}>()

const emit = defineEmits<{
  select: [id: number]
}>()
</script>

<template>
  <div
    class="group relative backdrop-blur-xl bg-white/10 rounded-2xl border border-white/20 p-6 cursor-pointer
           transition-all duration-300 hover:bg-white/15 hover:scale-[1.02] hover:shadow-xl hover:shadow-blue-500/10"
    @click="emit('select', character.id)"
  >
    <!-- 头像 -->
    <div class="flex justify-center mb-4">
      <div class="relative">
        <div class="absolute inset-0 bg-blue-500/30 rounded-full blur-md group-hover:bg-blue-400/40 transition-all"></div>
        <img
          :src="character.avatar"
          :alt="character.name"
          class="relative w-20 h-20 rounded-full object-cover ring-2 ring-white/30 group-hover:ring-blue-400/50 transition-all"
        />
      </div>
    </div>

    <!-- 角色信息 -->
    <div class="text-center">
      <h3 class="text-lg font-semibold text-white mb-1">{{ character.name }}</h3>
      <p class="text-sm text-gray-300 line-clamp-2">{{ character.description }}</p>
    </div>

    <!-- 悬浮按钮 -->
    <div class="absolute inset-x-4 bottom-4 opacity-0 group-hover:opacity-100 transition-opacity">
      <button
        class="w-full py-2 bg-gradient-to-r from-blue-500 to-blue-700 text-white text-sm font-medium rounded-lg
               hover:from-blue-600 hover:to-blue-800 transition-all"
      >
        开始对话
      </button>
    </div>
  </div>
</template>

<style scoped>
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
