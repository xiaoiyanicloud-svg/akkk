<template>
  <div class="relative overflow-hidden bg-slate-950 select-none">
    <!-- Top-Right Voice Narrator Toggle Capsule -->
    <button
      type="button"
      class="absolute top-2.5 right-2.5 z-20 flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl text-[11px] font-semibold backdrop-blur-md transition border shadow-xs"
      :class="
        store.voiceEnabled
          ? 'bg-emerald-600/95 text-white border-emerald-400/60'
          : 'bg-slate-950/75 text-slate-100 border-white/15 hover:bg-slate-900'
      "
      @click.stop="toggleVoice"
    >
      <Volume2 v-if="store.voiceEnabled" class="w-3.5 h-3.5" />
      <VolumeX v-else class="w-3.5 h-3.5 text-amber-400" />
      <span>{{ store.voiceEnabled ? t('step.voiceOn') : t('step.voiceOff') }}</span>
    </button>

    <!-- Unobstructed 16:10 Visual Stage (Zero Duplicated Paragraph Overlay) -->
    <div class="relative w-full aspect-[16/10] bg-slate-950 cursor-pointer group" @click="$emit('zoom')">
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

      <!-- Discreet Bottom-Right Zoom Pill -->
      <div
        class="pointer-events-none absolute bottom-2.5 right-2.5 z-10 inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-slate-950/75 border border-white/15 text-[10px] font-medium text-slate-200 backdrop-blur-sm"
      >
        <ZoomIn class="w-3 h-3 text-amber-400" />
        <span>{{ store.lang === 'zh' ? '放大图纸' : store.lang === 'de' ? 'Zoomen' : 'Zoom' }}</span>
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
