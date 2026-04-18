<!-- src/views/chat/ChatView.vue -->
<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useChatStore } from '@/stores/chat'
import { getCharacterDetail } from '@/api/character'
import type { CharacterDetail } from '@/types/character'
import type { Message } from '@/types/chat'
import MessageBubble from '@/components/MessageBubble.vue'
import ChatInput from '@/components/ChatInput.vue'
import TypingIndicator from '@/components/TypingIndicator.vue'
import ConversationDrawer from '@/components/ConversationDrawer.vue'
import AudioWaveform from '@/components/AudioWaveform.vue'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

const character = ref<CharacterDetail | null>(null)
const menuOpen = ref(false)
const drawerVisible = ref(false)
const deleteConfirmVisible = ref(false)
const toastMessage = ref('')
const toastVisible = ref(false)

const messagesContainer = ref<HTMLDivElement | null>(null)
const isNearBottom = ref(true)

function showToast(message: string) {
  toastMessage.value = message
  toastVisible.value = true
  setTimeout(() => {
    toastVisible.value = false
  }, 3000)
}

async function scrollToBottom() {
  await nextTick()
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

function checkScrollPosition() {
  const el = messagesContainer.value
  if (!el) return
  const threshold = 100
  isNearBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < threshold
}

async function handleScroll() {
  checkScrollPosition()
  const el = messagesContainer.value
  if (!el || el.scrollTop > 50 || !chatStore.hasMore) return

  const prevHeight = el.scrollHeight
  await chatStore.loadMoreMessages()
  await nextTick()
  el.scrollTop = el.scrollHeight - prevHeight
}

watch(
  () => chatStore.streamingContent,
  () => {
    if (isNearBottom.value) {
      scrollToBottom()
    }
  }
)

watch(
  () => chatStore.messages.length,
  () => {
    if (isNearBottom.value) {
      scrollToBottom()
    }
  }
)

async function handleSend(content: string) {
  const result = await chatStore.sendMessage(content)
  if (!result.success && result.errorMessage) {
    showToast(result.errorMessage)
  }
  scrollToBottom()
}

async function loadCharacter(id: number) {
  try {
    const res = await getCharacterDetail(id)
    if (res.code === 0 && res.data) {
      character.value = res.data
    }
  } catch {
    // 角色加载失败不影响聊天
  }
}

onMounted(async () => {
  const charId = Number(route.params.characterId)
  if (!charId) {
    router.replace('/characters')
    return
  }

  await Promise.all([
    loadCharacter(charId),
    chatStore.loadConversation(charId),
  ])

  scrollToBottom()
})

onUnmounted(() => {
  chatStore.reset()
})

function toggleMenu() {
  menuOpen.value = !menuOpen.value
}

function closeMenu() {
  menuOpen.value = false
}

function showDrawer() {
  drawerVisible.value = true
  closeMenu()
}

async function handleNewConversation() {
  closeMenu()
  if (!chatStore.characterId) return
  await chatStore.createNewConversation(chatStore.characterId)
  scrollToBottom()
}

function confirmDelete() {
  closeMenu()
  deleteConfirmVisible.value = true
}

async function handleDelete() {
  deleteConfirmVisible.value = false
  const charId = chatStore.characterId
  const success = await chatStore.removeConversation()
  if (success && charId) {
    greetingMessage.value = null
    await chatStore.createNewConversation(charId)
    scrollToBottom()
  } else {
    showToast('删除失败')
  }
}

function handleDrawerSelect(id: number) {
  drawerVisible.value = false
  chatStore.switchConversation(id)
  scrollToBottom()
}

function goBack() {
  router.push('/characters')
}

// Greeting logic: 只在初始加载时设置，不清除
const greetingMessage = ref<Message | null>(null)
watch(
  () => [character.value, chatStore.loading] as const,
  () => {
    if (
      !greetingMessage.value &&
      character.value?.greeting &&
      !chatStore.isStreaming &&
      !chatStore.loading
    ) {
      greetingMessage.value = {
        role: 'assistant',
        content: character.value.greeting,
        id: -1,
        createdAt: '',
      }
    }
  },
  { immediate: true }
)
</script>

<template>
  <div class="flex flex-col h-screen bg-white">
    <!-- 顶栏 -->
    <header class="flex items-center justify-between px-4 h-14 border-b border-black/10 bg-white flex-shrink-0">
      <div class="flex items-center gap-3">
        <button
          @click="goBack"
          class="w-8 h-8 flex items-center justify-center rounded-full hover:bg-black/5 text-black/60 transition-colors"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <div v-if="character" class="flex items-center gap-2">
          <span class="text-sm font-medium text-black">{{ character.name }}</span>
          <span class="text-xs text-black/40">{{ character.description }}</span>
        </div>
      </div>

      <div class="relative">
        <button
          @click="toggleMenu"
          class="w-8 h-8 flex items-center justify-center rounded-full hover:bg-black/5 text-black/60 transition-colors"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01" />
          </svg>
        </button>

        <Transition name="menu">
          <div
            v-if="menuOpen"
            class="absolute right-0 top-full mt-1 w-36 bg-white border border-black/10 rounded-lg shadow-lg overflow-hidden z-50"
          >
            <button
              @click="showDrawer"
              class="w-full text-left px-4 py-2.5 text-sm text-black hover:bg-black/5 transition-colors"
            >
              历史会话
            </button>
            <button
              @click="handleNewConversation"
              class="w-full text-left px-4 py-2.5 text-sm text-black hover:bg-black/5 transition-colors"
            >
              新建会话
            </button>
            <button
              @click="confirmDelete"
              class="w-full text-left px-4 py-2.5 text-sm text-figma-error hover:bg-black/5 transition-colors"
            >
              删除会话
            </button>
          </div>
        </Transition>

        <div v-if="menuOpen" class="fixed inset-0 z-40" @click="closeMenu" />
      </div>
    </header>

    <!-- 消息区域 -->
    <div
      ref="messagesContainer"
      class="flex-1 overflow-y-auto px-4 py-4 space-y-4"
      @scroll="handleScroll"
    >
      <div v-if="chatStore.hasMore && chatStore.messages.length > 0" class="flex justify-center py-2">
        <div class="animate-spin rounded-full h-5 w-5 border-2 border-black/20 border-t-transparent" />
      </div>

      <div v-if="chatStore.loading && chatStore.messages.length === 0" class="flex items-center justify-center h-full">
        <div class="animate-spin rounded-full h-8 w-8 border-2 border-black border-t-transparent" />
      </div>

      <div v-else-if="chatStore.error && chatStore.messages.length === 0" class="flex flex-col items-center justify-center h-full">
        <p class="text-figma-error mb-3 text-sm">{{ chatStore.error }}</p>
        <button
          @click="chatStore.loadConversation(chatStore.characterId!)"
          class="px-5 py-2 bg-black text-white text-sm rounded-[50px] hover:bg-black/80 transition-colors"
        >
          重试
        </button>
      </div>

      <template v-if="!chatStore.loading || chatStore.messages.length > 0">
        <MessageBubble
          v-if="greetingMessage"
          :message="greetingMessage"
          :avatar-url="character?.avatar"
        />

        <MessageBubble
          v-for="msg in chatStore.messages"
          :key="msg.id"
          :message="msg"
          :avatar-url="character?.avatar"
        />

        <MessageBubble
          v-if="chatStore.isStreaming && chatStore.streamingContent"
          :message="{ id: -2, role: 'assistant' as const, content: '', createdAt: '' }"
          :avatar-url="character?.avatar"
          :is-streaming="true"
          :streaming-text="chatStore.streamingContent"
          :is-waiting-for-audio="chatStore.isWaitingForAudio"
        />

        <div
          v-if="chatStore.isPlaying"
          class="flex items-center gap-1.5 pl-11"
        >
          <AudioWaveform :active="true" />
          <span class="text-xs text-black/40">播放中</span>
        </div>

        <TypingIndicator
          v-if="chatStore.isStreaming && !chatStore.streamingContent"
          :avatar-url="character?.avatar"
        />
      </template>
    </div>

    <!-- 输入区域 -->
    <ChatInput
      :disabled="chatStore.isStreaming"
      :is-muted="chatStore.isMuted"
      @send="handleSend"
      @toggle-mute="chatStore.toggleMute()"
    />

    <!-- 历史会话抽屉 -->
    <ConversationDrawer
      :visible="drawerVisible"
      :conversations="chatStore.characterConversations"
      :current-id="chatStore.currentConversation?.id ?? null"
      @close="drawerVisible = false"
      @select="handleDrawerSelect"
    />

    <!-- 删除确认弹窗 -->
    <Teleport to="body">
      <Transition name="modal">
        <div
          v-if="deleteConfirmVisible"
          class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/30"
          @click="deleteConfirmVisible = false"
        >
          <div
            class="w-full max-w-xs bg-white rounded-lg border border-black/5 p-6 shadow-xl"
            @click.stop
          >
            <p class="text-sm text-black mb-5">确定删除这个会话？删除后无法恢复。</p>
            <div class="flex gap-3 justify-end">
              <button
                @click="deleteConfirmVisible = false"
                class="px-4 py-2 text-sm text-black/60 hover:bg-black/5 rounded-lg transition-colors"
              >
                取消
              </button>
              <button
                @click="handleDelete"
                class="px-4 py-2 text-sm bg-figma-error text-white rounded-lg hover:opacity-80 transition-colors"
              >
                删除
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <!-- Toast 提示 -->
    <Teleport to="body">
      <Transition name="toast">
        <div
          v-if="toastVisible"
          class="fixed top-4 left-1/2 -translate-x-1/2 z-50 px-5 py-2.5 bg-black text-white text-sm rounded-lg shadow-lg"
        >
          {{ toastMessage }}
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
.menu-enter-active,
.menu-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}
.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.toast-enter-active,
.toast-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translate(-50%, -8px);
}
</style>
