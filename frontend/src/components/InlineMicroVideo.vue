<template>
  <div class="relative rounded-2xl overflow-hidden bg-zinc-950 border border-stone-200 shadow-xs">
    <!-- Voice guide toggle capsule top-right -->
    <button
      type="button"
      class="absolute top-2.5 right-2.5 z-20 flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-semibold backdrop-blur-md transition border"
      :class="
        store.voiceEnabled
          ? 'bg-emerald-600/95 text-white border-emerald-500'
          : 'bg-zinc-950/75 text-zinc-200 border-white/15 hover:bg-zinc-900'
      "
      @click.stop="toggleVoice"
    >
      <Volume2 v-if="store.voiceEnabled" class="w-3.5 h-3.5" />
      <VolumeX v-else class="w-3.5 h-3.5 text-amber-400" />
      <span>{{ store.voiceEnabled ? t('step.voiceOn') : t('step.voiceOff') }}</span>
    </button>

    <!-- Video or Precision Schematic Display -->
    <div class="relative w-full aspect-[16/10] bg-zinc-950 select-none cursor-pointer" @click="$emit('zoom')">
      <video
        v-if="step.video_url && !forcePosterFallback"
        :key="step.video_url"
        ref="videoRef"
        :src="step.video_url"
        :poster="step.poster_url"
        autoplay
        muted
        loop
        playsinline
        webkit-playsinline
        x5-playsinline
        x5-video-player-type="h5-page"
        class="w-full h-full object-cover"
        @loadeddata="onVideoLoaded"
        @error="forcePosterFallback = true"
      />
      <HardwareDiagramCanvas
        v-else
        :step-id="step.step_id"
        :poster-url="step.poster_url"
        :title="store.tText(step.title)"
        :hotspots="step.hotspots"
      />

      <!-- Architectural Hard-Subtitle Strip -->
      <div
        class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-zinc-950/95 via-zinc-950/75 to-transparent px-3.5 pt-7 pb-2.5 flex items-end justify-between gap-2.5 pointer-events-none"
      >
        <p class="text-white text-xs sm:text-[13px] font-medium leading-snug line-clamp-2">
          {{ store.tText(step.instruction) }}
        </p>
        <span class="shrink-0 w-7 h-7 rounded-lg bg-white/15 border border-white/15 text-white flex items-center justify-center backdrop-blur-sm">
          <ZoomIn class="w-3.5 h-3.5" />
        </span>
      </div>
    </div>

    <div
      v-if="slowFallbackNotice"
      class="bg-amber-50 text-amber-900 text-[11px] font-medium px-3 py-1.5 border-t border-amber-200"
    >
      {{ t('step.slowFallback') }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { Volume2, VolumeX, ZoomIn } from 'lucide-vue-next'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useGuideStore } from '../stores/useGuideStore'
import type { GuideStep } from '../types/guide'
import HardwareDiagramCanvas from './HardwareDiagramCanvas.vue'

const props = defineProps<{ step: GuideStep }>()
defineEmits<{ (e: 'zoom'): void }>()

const { t } = useI18n()
const store = useGuideStore()
const videoRef = ref<HTMLVideoElement | null>(null)
const forcePosterFallback = ref(false)
const slowFallbackNotice = ref(false)
const videoLoaded = ref(false)
let loadTimer: number | null = null
let activeAudio: HTMLAudioElement | null = null

function startTimeoutCheck() {
  forcePosterFallback.value = !props.step.video_url
  slowFallbackNotice.value = false
  videoLoaded.value = false
  if (loadTimer) clearTimeout(loadTimer)
  if (props.step.video_url) {
    loadTimer = window.setTimeout(() => {
      if (!videoLoaded.value) {
        forcePosterFallback.value = true
        slowFallbackNotice.value = true
      }
    }, 2500)
  }
}

function onVideoLoaded() {
  videoLoaded.value = true
  if (loadTimer) clearTimeout(loadTimer)
}

function stopSpeech() {
  if (activeAudio) {
    activeAudio.pause()
    activeAudio = null
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
}

function speakStep() {
  stopSpeech()
  if (!store.voiceEnabled) return
  const mp3 = props.step.voice_url?.[store.lang] || props.step.voice_url?.en
  if (mp3) {
    activeAudio = new Audio(mp3)
    activeAudio.play().catch(() => {})
    return
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    const text = `${store.tText(props.step.title)}。${store.tText(props.step.instruction)}`
    const utt = new SpeechSynthesisUtterance(text)
    utt.lang = store.lang === 'zh' ? 'zh-CN' : store.lang === 'de' ? 'de-DE' : 'en-US'
    window.speechSynthesis.speak(utt)
  }
}

function toggleVoice() {
  store.voiceEnabled = !store.voiceEnabled
  if (store.voiceEnabled) {
    speakStep()
  } else {
    stopSpeech()
  }
}

watch(
  () => [props.step.step_id, store.lang],
  () => {
    startTimeoutCheck()
    if (store.voiceEnabled) speakStep()
  },
)

onMounted(() => {
  startTimeoutCheck()
  if (store.voiceEnabled) speakStep()
})

onBeforeUnmount(() => {
  if (loadTimer) clearTimeout(loadTimer)
  stopSpeech()
})
</script>
