// src/composables/useAudioPlayer.ts
import { ref } from 'vue'

export function useAudioPlayer() {
  const isPlaying = ref(false)
  const isMuted = ref(false)

  const queue: HTMLAudioElement[] = []
  let currentAudio: HTMLAudioElement | null = null

  function releaseAudio(audio: HTMLAudioElement) {
    // Detach handlers BEFORE clearing src to prevent re-entrant error loop
    audio.onended = null
    audio.onerror = null
    audio.pause()
    audio.removeAttribute('src')
    const url = audio.dataset.blobUrl
    if (url) {
      URL.revokeObjectURL(url)
      delete audio.dataset.blobUrl
    }
  }

  function playNext() {
    if (queue.length === 0) {
      isPlaying.value = false
      currentAudio = null
      return
    }

    const audio = queue.shift()!
    currentAudio = audio
    isPlaying.value = true

    audio.onended = () => {
      releaseAudio(audio)
      if (currentAudio === audio) playNext()
    }

    audio.onerror = () => {
      console.warn('Audio playback failed, skipping')
      releaseAudio(audio)
      if (currentAudio === audio) playNext()
    }

    audio.play().catch(() => {
      console.warn('Audio play() rejected, skipping')
      releaseAudio(audio)
      if (currentAudio === audio) playNext()
    })
  }

  function enqueue(base64Audio: string) {
    if (isMuted.value) return

    try {
      const binary = atob(base64Audio)
      const bytes = new Uint8Array(binary.length)
      for (let i = 0; i < binary.length; i++) {
        bytes[i] = binary.charCodeAt(i)
      }
      const blob = new Blob([bytes], { type: 'audio/mp3' })
      const url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      audio.dataset.blobUrl = url
      queue.push(audio)

      if (!currentAudio) {
        playNext()
      }
    } catch (e) {
      console.warn('Failed to decode audio:', e)
    }
  }

  function stop() {
    if (currentAudio) {
      releaseAudio(currentAudio)
      currentAudio = null
    }
    for (const audio of queue) {
      releaseAudio(audio)
    }
    queue.length = 0
    isPlaying.value = false
  }

  function toggleMute() {
    isMuted.value = !isMuted.value
    if (isMuted.value) {
      stop()
    }
  }

  return { isPlaying, isMuted, enqueue, stop, toggleMute }
}
