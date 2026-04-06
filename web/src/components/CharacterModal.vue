<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { getCharacterDetail } from '@/api/character'
import type { CharacterDetail } from '@/types/character'

const props = defineProps<{
  visible: boolean
  characterId: number | null
}>()

const emit = defineEmits<{
  close: []
  startChat: [character: CharacterDetail]
}>()

const character = ref<CharacterDetail | null>(null)
const loading = ref(false)
const error = ref('')

// 监听 visible 变化，加载角色详情
watch(
  () => props.visible,
  async (visible) => {
    if (visible && props.characterId) {
      loading.value = true
      error.value = ''
      try {
        const res = await getCharacterDetail(props.characterId)
        if (res.code === 0 && res.data) {
          character.value = res.data
        } else {
          error.value = res.message || '加载失败'
        }
      } catch (e: any) {
        error.value = e.message || '加载失败'
      } finally {
        loading.value = false
      }
    } else {
      character.value = null
    }
  }
)

function handleClose() {
  emit('close')
}

function handleStartChat() {
  if (character.value) {
    emit('startChat', character.value)
  }
}

// 点击背景关闭
function handleBackdropClick(e: MouseEvent) {
  if (e.target === e.currentTarget) {
    handleClose()
  }
}

// 计算头像 URL
const avatarUrl = computed(() => {
  if (!character.value?.avatar) return ''
  return character.value.avatar
})
</script>

<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="visible"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
        @click="handleBackdropClick"
      >
        <div
          class="relative w-full max-w-md backdrop-blur-xl bg-slate-900/90 rounded-2xl border border-white/20 shadow-2xl overflow-hidden"
          @click.stop
        >
          <!-- 关闭按钮 -->
          <button
            @click="handleClose"
            class="absolute top-4 right-4 w-8 h-8 flex items-center justify-center rounded-full bg-white/10 hover:bg-white/20 text-gray-400 hover:text-white transition-colors"
          >
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>

          <!-- 加载中 -->
          <div v-if="loading" class="p-12 flex items-center justify-center">
            <div class="animate-spin rounded-full h-10 w-10 border-2 border-blue-500 border-t-transparent"></div>
          </div>

          <!-- 错误状态 -->
          <div v-else-if="error" class="p-8 text-center">
            <p class="text-red-400">{{ error }}</p>
            <button
              @click="handleClose"
              class="mt-4 px-4 py-2 bg-white/10 rounded-lg text-gray-300 hover:bg-white/20 transition-colors"
            >
              关闭
            </button>
          </div>

          <!-- 角色详情 -->
          <div v-else-if="character" class="p-6">
            <!-- 头像 -->
            <div class="flex justify-center mb-6">
              <div class="relative">
                <div class="absolute inset-0 bg-blue-500 rounded-full blur-xl opacity-30"></div>
                <img
                  :src="avatarUrl"
                  :alt="character.name"
                  class="relative w-24 h-24 rounded-full object-cover ring-4 ring-white/20"
                />
              </div>
            </div>

            <!-- 角色名和描述 -->
            <div class="text-center mb-6">
              <h2 class="text-2xl font-bold text-white mb-2">{{ character.name }}</h2>
              <p class="text-gray-400">{{ character.description }}</p>
            </div>

            <!-- 招呼语 -->
            <div class="relative mb-6 px-4">
              <div class="absolute -top-2 -left-1 text-4xl text-blue-500/30 font-serif">"</div>
              <p class="text-gray-300 italic text-center py-2">
                {{ character.greeting }}
              </p>
              <div class="absolute -bottom-4 -right-1 text-4xl text-blue-500/30 font-serif">"</div>
            </div>

            <!-- 技能标签 -->
            <div v-if="character.skills && character.skills.length > 0" class="mb-6">
              <p class="text-sm text-gray-500 mb-2 text-center">特殊技能</p>
              <div class="flex flex-wrap gap-2 justify-center">
                <span
                  v-for="skill in character.skills"
                  :key="skill.id"
                  class="group relative px-3 py-1 bg-blue-500/20 border border-blue-500/30 rounded-full text-sm text-blue-300 cursor-help"
                >
                  {{ skill.name }}
                  <!-- 悬浮提示 -->
                  <span
                    v-if="skill.desc"
                    class="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-slate-800 border border-slate-600 rounded text-xs text-gray-300 whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-10"
                  >
                    {{ skill.desc }}
                  </span>
                </span>
              </div>
            </div>

            <!-- 开始对话按钮 -->
            <button
              @click="handleStartChat"
              class="w-full py-3 bg-gradient-to-r from-blue-500 to-blue-700 text-white font-medium rounded-xl
                     hover:from-blue-600 hover:to-blue-800 transform hover:scale-[1.02] transition-all shadow-lg"
            >
              开始对话
            </button>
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

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .relative,
.modal-leave-active .relative {
  transition: transform 0.2s ease;
}

.modal-enter-from .relative,
.modal-leave-to .relative {
  transform: scale(0.95);
}
</style>
