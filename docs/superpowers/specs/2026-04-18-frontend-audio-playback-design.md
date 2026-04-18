# Phase 4.3 前端音频播放设计

## 目标

在前端聊天界面集成语音播报功能：SSE 流式对话时自动播放 AI 回复的语音，用户可通过静音按钮关闭。

## 背景

Phase 4.2 已完成后端 SSE 语音集成。Go 后端通过 SSE 发送 `sentence`（句子文本）和 `audio`（base64 MP3）事件，前端当前仅处理 `chunk`/`done`/`error`，忽略 audio 事件。本阶段补齐前端音频播放能力。

## 技术方案

**HTMLAudioElement 方案：** base64 MP3 → Blob URL → `new Audio().play()`，监听 `ended` 事件按序播放队列。

选择理由：MP3 是浏览器原生支持的格式，链路简单可靠，代码量少。Web Audio API 的精细控制（音量、变速）本场景不需要。

## 架构与数据流

```
SSE audio 事件 (base64 MP3)
  → useAudioPlayer.enqueue(base64)
  → 内部: base64 → Blob → URL.createObjectURL → new Audio(url)
  → play() → ended 事件 → 播放下一条
  → 队列空 → isPlaying = false
```

## 文件变更

| 文件 | 变更 | 职责 |
|------|------|------|
| `composables/useAudioPlayer.ts` | 新建 | 音频队列播放引擎 |
| `components/AudioWaveform.vue` | 新建 | 竖条波形动画组件 |
| `types/chat.ts` | 修改 | 扩展 SSEEvent/SSECallbacks |
| `api/chat.ts` | 修改 | switch 加 sentence/audio 分支 |
| `composables/useSSEStream.ts` | 修改 | 暴露 onAudio 回调 |
| `stores/chat.ts` | 修改 | 集成 useAudioPlayer |
| `components/ChatInput.vue` | 修改 | 输入栏左侧加静音按钮 |
| `views/chat/ChatView.vue` | 修改 | 播放时显示波形图标 |

## 核心组件接口

### useAudioPlayer composable

```typescript
export function useAudioPlayer() {
  const isPlaying = ref(false)
  const isMuted = ref(false)

  function enqueue(base64Audio: string): void {
    if (isMuted.value) return
    // base64 → Blob → URL.createObjectURL → new Audio(url)
    // 推入队列，若当前未播放则立即开始
  }

  function stop(): void {
    // 停止当前播放 + 清空队列 + 释放 Blob URL
  }

  function toggleMute(): void {
    // 切换静音状态
  }

  return { isPlaying, isMuted, enqueue, stop, toggleMute }
}
```

**行为规则：**
- `enqueue` 时若静音，直接丢弃不入队
- 队列按 FIFO 顺序播放，当前音频 `ended` 后自动播下一条
- 队列清空时 `isPlaying = false`
- `stop()` 停止当前播放、清空队列、释放所有 Blob URL（防内存泄漏）
- 切换会话或发送新消息时调用 `stop()`

### AudioWaveform 组件

```vue
<script setup lang="ts">
defineProps<{ active: boolean }>()
</script>
```

- 纯 CSS 动画，5 根竖条通过 `scaleY` 交替伸缩
- `active=true` 时播放动画，`active=false` 时静止
- 黑白色系，遵循 DESIGN.md

### SSE 类型扩展

```typescript
// types/chat.ts
export type SSEEvent =
  | { type: 'chunk'; content: string }
  | { type: 'sentence'; content: string }    // 新增：句子文本（预留）
  | { type: 'audio'; content: string }       // 新增：base64 MP3
  | { type: 'done'; messageId: number }
  | { type: 'error'; code: number; message: string }

export interface SSECallbacks {
  onChunk: (content: string) => void
  onSentence: (text: string) => void         // 新增
  onAudio: (base64: string) => void          // 新增
  onDone: (messageId: number) => void
  onError: (code: number, message: string) => void
}
```

### Store 集成

```typescript
// stores/chat.ts
const { isPlaying, isMuted, enqueue, stop, toggleMute } = useAudioPlayer()

// sendMessage 的 startStream 中:
onAudio: (base64: string) => {
  if (!isMuted.value) enqueue(base64)
}

// 切换会话、发送新消息前调用 stop()
```

## UI 设计

### 静音按钮

- 位置：ChatInput 输入栏左侧
- 样式：喇叭图标，遵循 DESIGN.md 黑白风格
  - 未静音：黑色喇叭
  - 已静音：灰色喇叭 + 斜线
- 交互：点击切换静音状态

### 波形图标

- 位置：流式消息气泡左下角（角色头像旁）
- 显示条件：`isStreaming && isPlaying`
- 样式：5 根竖条波形，纯 CSS 动画，黑白色系

## 播放生命周期

```
用户发消息 → SSE 开始
  → chunk 事件 → 打字机效果（已有）
  → audio 事件 → enqueue → 播放 → 波形动画显示
  → done 事件 → 打字机结束
  → 音频队列播完 → isPlaying = false → 波形动画消失
```

切换会话/发送新消息时调用 `stop()` 清空队列。

## 错误处理

- 单条音频解码/播放失败：`console.warn` 跳过，继续播下一条
- 不影响文本流（TTS 在 ai-service 已做降级，audio 事件可选）
- 不需要用户可见的错误提示

## 不包含（YAGNI）

- 播放进度条
- 重放按钮
- 音量控制
- 播放速度调节
- `sentence` 事件的使用（预留，未来可用于句子高亮）
