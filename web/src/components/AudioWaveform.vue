<!-- src/components/AudioWaveform.vue -->
<script setup lang="ts">
defineProps<{ active: boolean }>()
</script>

<template>
  <div class="audio-waveform" :class="{ active }">
    <span class="bar" />
    <span class="bar" />
    <span class="bar" />
    <span class="bar" />
    <span class="bar" />
  </div>
</template>

<style scoped>
.audio-waveform {
  display: inline-flex;
  align-items: flex-end;
  gap: 2px;
  height: 16px;
}

.bar {
  display: block;
  width: 3px;
  height: 4px;
  background: #000;
  border-radius: 1.5px;
  transition: height 0.2s ease;
}

.active .bar:nth-child(1) {
  animation: waveform-bar 0.6s ease-in-out infinite;
}
.active .bar:nth-child(2) {
  animation: waveform-bar 0.6s ease-in-out 0.1s infinite;
}
.active .bar:nth-child(3) {
  animation: waveform-bar 0.6s ease-in-out 0.2s infinite;
}
.active .bar:nth-child(4) {
  animation: waveform-bar 0.6s ease-in-out 0.3s infinite;
}
.active .bar:nth-child(5) {
  animation: waveform-bar 0.6s ease-in-out 0.15s infinite;
}

@keyframes waveform-bar {
  0%, 100% {
    height: 4px;
  }
  50% {
    height: 16px;
  }
}
</style>
