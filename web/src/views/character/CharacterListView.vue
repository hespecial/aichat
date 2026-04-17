<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { getCharacterList } from '@/api/character'
import CharacterCard from '@/components/CharacterCard.vue'
import CharacterModal from '@/components/CharacterModal.vue'
import type { CharacterBrief, CharacterDetail } from '@/types/character'

const router = useRouter()
const userStore = useUserStore()

// 角色列表
const characters = ref<CharacterBrief[]>([])
const loading = ref(true)
const error = ref('')

// 弹窗状态
const modalVisible = ref(false)
const selectedCharacterId = ref<number | null>(null)

// 加载角色列表
async function loadCharacters() {
  loading.value = true
  error.value = ''
  try {
    const res = await getCharacterList()
    if (res.code === 0 && res.data) {
      characters.value = res.data.characters
    } else {
      error.value = res.message || '加载失败'
    }
  } catch (e: any) {
    error.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

// 点击角色卡片
function handleCardSelect(id: number) {
  selectedCharacterId.value = id
  modalVisible.value = true
}

// 关闭弹窗
function handleModalClose() {
  modalVisible.value = false
  selectedCharacterId.value = null
}

// 开始对话
function handleStartChat(character: CharacterDetail) {
  handleModalClose()
  router.push({ name: 'chat', params: { characterId: character.id } })
}

// 退出登录
function handleLogout() {
  userStore.logout()
}

onMounted(() => {
  loadCharacters()
})
</script>

<template>
  <div class="min-h-screen bg-white">
    <!-- 顶部导航栏 -->
    <header class="bg-gradient-to-r from-black to-neutral-500">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="flex items-center justify-between h-16">
          <!-- Logo -->
          <div class="flex items-center space-x-3">
            <div class="w-9 h-9 rounded-full bg-white/15 flex items-center justify-center">
              <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
              </svg>
            </div>
            <span class="text-xl font-normal text-white tracking-[-0.26px]">AI Chat</span>
          </div>

          <!-- 用户信息 -->
          <div class="flex items-center space-x-4">
            <template v-if="userStore.isLoggedIn">
              <span class="text-sm text-white/60">
                欢迎，<span class="text-white font-medium">{{ userStore.user?.username }}</span>
              </span>
              <button
                @click="handleLogout"
                class="px-5 py-2 text-sm text-white/60 hover:text-white hover:bg-white/10 rounded-[50px] transition-colors font-medium"
              >
                退出登录
              </button>
            </template>
            <router-link
              v-else
              to="/auth"
              class="px-5 py-2 text-sm bg-white text-black rounded-[50px] font-medium hover:bg-white/90 transition-colors"
            >
              登录
            </router-link>
          </div>
        </div>
      </div>
    </header>

    <!-- 主内容区域 -->
    <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      <!-- 页面标题 -->
      <div class="text-center mb-10">
        <h1 class="text-4xl font-normal text-black mb-3 tracking-[-0.96px]">角色大厅</h1>
        <p class="text-lg text-black/40 font-light tracking-[-0.1px]">选择一个角色，开始沉浸式对话体验</p>
      </div>

      <!-- 加载中 -->
      <div v-if="loading" class="flex items-center justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-2 border-black border-t-transparent"></div>
      </div>

      <!-- 错误状态 -->
      <div v-else-if="error" class="text-center py-20">
        <p class="text-figma-error mb-4">{{ error }}</p>
        <button
          @click="loadCharacters"
          class="px-6 py-2.5 bg-black text-white rounded-[50px] font-medium hover:bg-black/80 transition-colors"
        >
          重试
        </button>
      </div>

      <!-- 角色列表 -->
      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        <CharacterCard
          v-for="character in characters"
          :key="character.id"
          :character="character"
          @select="handleCardSelect"
        />
      </div>

      <!-- 空状态 -->
      <div v-if="!loading && !error && characters.length === 0" class="text-center py-20">
        <p class="text-black/40">暂无角色，请稍后再来</p>
      </div>
    </main>

    <!-- 角色详情弹窗 -->
    <CharacterModal
      :visible="modalVisible"
      :character-id="selectedCharacterId"
      @close="handleModalClose"
      @start-chat="handleStartChat"
    />
  </div>
</template>
