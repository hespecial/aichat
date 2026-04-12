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
    class="group bg-white rounded-lg border border-black/5 p-6 cursor-pointer
           transition-all duration-200 hover:border-black/15 hover:shadow-lg hover:shadow-black/5"
    @click="emit('select', character.id)"
  >
    <!-- 头像 -->
    <div class="flex justify-center mb-4">
      <img
        :src="character.avatar"
        :alt="character.name"
        class="w-20 h-20 rounded-full object-cover ring-2 ring-black/5 group-hover:ring-black/10 transition-all"
      />
    </div>

    <!-- 角色信息 -->
    <div class="text-center">
      <h3 class="text-lg font-bold text-black mb-1">{{ character.name }}</h3>
      <p class="text-sm text-black/40 font-light tracking-[-0.1px] line-clamp-2">{{ character.description }}</p>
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
