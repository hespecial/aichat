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
  // TODO: 跳转到聊天页面
  console.log('开始对话:', character)
  handleModalClose()
}

// 退出登录
function handleLogout() {
  userStore.logout()
  // 角色广场对游客开放，留在当前页
}

onMounted(() => {
  loadCharacters()
})
</script>

<template>
  <div class="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900 relative overflow-hidden">
    <!-- 装饰性背景元素 -->
    <div class="absolute top-20 left-20 w-64 h-64 bg-blue-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse"></div>
    <div class="absolute top-40 right-20 w-72 h-72 bg-indigo-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse" style="animation-delay: 1s;"></div>
    <div class="absolute bottom-20 left-1/2 w-80 h-80 bg-blue-600 rounded-full mix-blend-multiply filter blur-xl opacity-15 animate-pulse" style="animation-delay: 2s;"></div>

    <!-- 顶部导航栏 -->
    <header class="relative z-10 backdrop-blur-md bg-white/5 border-b border-white/10">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="flex items-center justify-between h-16">
          <!-- Logo -->
          <div class="flex items-center space-x-3">
            <div class="w-10 h-10 rounded-full bg-gradient-to-r from-blue-500 to-blue-700 flex items-center justify-center">
              <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"></path>
              </svg>
            </div>
            <span class="text-xl font-bold text-white">AI Chat</span>
          </div>

          <!-- 用户信息 -->
          <div class="flex items-center space-x-4">
            <template v-if="userStore.isLoggedIn">
              <div class="text-sm text-gray-300">
                欢迎，<span class="text-white font-medium">{{ userStore.user?.username }}</span>
              </div>
              <button
                @click="handleLogout"
                class="px-4 py-2 text-sm text-gray-400 hover:text-white hover:bg-white/10 rounded-lg transition-colors"
              >
                退出登录
              </button>
            </template>
            <router-link
              v-else
              to="/auth"
              class="px-4 py-2 text-sm bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
            >
              登录
            </router-link>
          </div>
        </div>
      </div>
    </header>

    <!-- 主内容区域 -->
    <main class="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <!-- 页面标题 -->
      <div class="text-center mb-10">
        <h1 class="text-3xl font-bold text-white mb-2">角色大厅</h1>
        <p class="text-gray-400">选择一个角色，开始沉浸式对话体验</p>
      </div>

      <!-- 加载中 -->
      <div v-if="loading" class="flex items-center justify-center py-20">
        <div class="animate-spin rounded-full h-12 w-12 border-2 border-blue-500 border-t-transparent"></div>
      </div>

      <!-- 错误状态 -->
      <div v-else-if="error" class="text-center py-20">
        <p class="text-red-400 mb-4">{{ error }}</p>
        <button
          @click="loadCharacters"
          class="px-6 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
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
        <p class="text-gray-400">暂无角色，请稍后再来</p>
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
