<template>
  <div class="relative overflow-hidden bg-[#111827] select-none">
    <!-- Top-Right Voice Narrator Controls -->
    <div class="absolute top-2.5 right-2.5 z-20 flex items-center gap-1.5">
      <button
        v-if="store.voiceEnabled"
        type="button"
        class="flex items-center gap-1 px-2 py-1 rounded-[10px] text-[11px] font-semibold backdrop-blur-md transition border bg-[#111827]/75 text-white border-white/15 hover:bg-[#111827]/90 cursor-pointer"
        @click.stop="speakStep"
      >
        <RotateCcw class="w-3 h-3 text-slate-200" />
        <span>{{ store.lang === 'zh' ? '重听' : store.lang === 'de' ? 'Neu' : 'Replay' }}</span>
      </button>

      <button
        type="button"
        class="flex items-center gap-1.5 px-2.5 py-1 rounded-[10px] text-[11px] font-semibold backdrop-blur-md transition border bg-[#111827]/75 text-white border-white/15 hover:bg-[#111827]/90 cursor-pointer"
        @click.stop="toggleVoice"
      >
        <span
          v-if="store.voiceEnabled"
          class="inline-flex items-end gap-[2px] h-3 shrink-0"
          aria-hidden="true"
        >
          <span
            class="w-[2px] rounded-full bg-[#38BDF8] transition-all"
            :class="isSpeaking ? 'h-2.5 animate-pulse' : 'h-1.5'"
          />
          <span
            class="w-[2px] rounded-full bg-[#2563EB] transition-all"
            :class="isSpeaking ? 'h-3 animate-pulse' : 'h-2'"
          />
          <span
            class="w-[2px] rounded-full bg-[#38BDF8] transition-all"
            :class="isSpeaking ? 'h-2 animate-pulse' : 'h-1'"
          />
        </span>
        <Volume2 v-if="store.voiceEnabled" class="w-3.5 h-3.5 text-[#38BDF8]" />
        <VolumeX v-else class="w-3.5 h-3.5 text-slate-300" />
        <span>{{ store.voiceEnabled ? t('step.voiceOn') : t('step.voiceOff') }}</span>
      </button>
    </div>

    <!-- Unobstructed 16:10 Visual Stage -->
    <div v-if="step.poster_url || (step.video_url && !forcePosterFallback)" class="relative w-full aspect-[16/10] bg-[#111827] cursor-pointer group" @click="step.poster_url && $emit('zoom')">
      <video
        v-if="step.video_url && !forcePosterFallback"
        :key="`${step.step_id}:${step.video_url}`"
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
        @play="isVideoPlaying = true"
        @pause="isVideoPlaying = false"
        @error="onVideoError"
      />
      <HardwareDiagramCanvas
        v-else
        :step-id="step.step_id"
        :poster-url="step.poster_url"
        :title="store.tText(step.title)"
        :hotspots="step.hotspots"
      />

      <!-- Bottom-Left Play/Pause Micro-Control (Video Active Only) -->
      <button
        v-if="step.video_url && !forcePosterFallback"
        type="button"
        :aria-label="isVideoPlaying ? 'Pause video' : 'Play video'"
        class="absolute bottom-2.5 left-2.5 z-10 inline-flex items-center gap-1 px-2 py-1 rounded-[8px] bg-[#111827]/75 border border-white/15 text-[10px] font-medium text-white backdrop-blur-sm hover:bg-[#111827]/90 cursor-pointer"
        @click.stop="toggleVideoPlay"
      >
        <Pause v-if="isVideoPlaying" class="w-3 h-3 text-slate-200" />
        <Play v-else class="w-3 h-3 text-slate-200" />
        <span>
          {{
            isVideoPlaying
              ? (store.lang === 'zh' ? '暂停' : store.lang === 'de' ? 'Pause' : 'Pause')
              : (store.lang === 'zh' ? '播放' : store.lang === 'de' ? 'Start' : 'Play')
          }}
        </span>
      </button>

      <!-- Discreet Bottom-Right Zoom Pill -->
      <div
        v-if="step.poster_url"
        class="pointer-events-none absolute bottom-2.5 right-2.5 z-10 inline-flex items-center gap-1 px-2 py-1 rounded-[8px] bg-[#111827]/75 border border-white/15 text-[10px] font-medium text-white backdrop-blur-sm"
      >
        <ZoomIn class="w-3 h-3 text-slate-200" />
        <span>{{ store.lang === 'zh' ? '放大' : store.lang === 'de' ? 'Zoom' : 'Zoom' }}</span>
      </div>
    </div>

    <div
      v-if="slowFallbackNotice"
      class="bg-[#F9FAFB] text-[#6B7280] text-[11px] font-medium px-3 py-1.5 border-t border-[#EAECF0]"
    >
      {{ t('step.slowFallback') }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { Pause, Play, RotateCcw, Volume2, VolumeX, ZoomIn } from 'lucide-vue-next'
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
const isVideoPlaying = ref(false)
const isSpeaking = ref(false)
let loadTimer: number | null = null
let activeAudio: HTMLAudioElement | null = null
let speakGeneration = 0

function startTimeoutCheck() {
  forcePosterFallback.value = !props.step.video_url
  slowFallbackNotice.value = false
  videoLoaded.value = false
  isVideoPlaying.value = false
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

function onVideoError() {
  if (loadTimer) {
    clearTimeout(loadTimer)
    loadTimer = null
  }
  isVideoPlaying.value = false
  forcePosterFallback.value = true
}

function toggleVideoPlay() {
  const el = videoRef.value
  if (!el) return
  if (el.paused) {
    el.play().catch(() => {
      isVideoPlaying.value = false
    })
  } else {
    el.pause()
  }
}

function stopSpeech() {
  speakGeneration++
  isSpeaking.value = false
  if (activeAudio) {
    activeAudio.onended = null
    activeAudio.onerror = null
    activeAudio.pause()
    activeAudio.src = ''
    activeAudio = null
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel()
  }
}

function speakStep() {
  stopSpeech()
  if (!store.voiceEnabled) return
  const gen = ++speakGeneration
  const mp3 = props.step.voice_url?.[store.lang]
  if (mp3) {
    const audio = new Audio(mp3)
    activeAudio = audio
    isSpeaking.value = true
    audio.onended = () => {
      if (gen === speakGeneration) isSpeaking.value = false
    }
    audio.onerror = () => {
      if (gen === speakGeneration) isSpeaking.value = false
    }
    audio.play().catch(() => {
      if (gen === speakGeneration) isSpeaking.value = false
    })
    return
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    const text = `${store.tText(props.step.title)}。${store.tText(props.step.instruction)}`
    const utt = new SpeechSynthesisUtterance(text)
    utt.lang = store.lang === 'zh' ? 'zh-CN' : store.lang === 'de' ? 'de-DE' : 'en-US'
    utt.onstart = () => {
      if (gen === speakGeneration) isSpeaking.value = true
    }
    utt.onend = () => {
      if (gen === speakGeneration) isSpeaking.value = false
    }
    utt.onerror = () => {
      if (gen === speakGeneration) isSpeaking.value = false
    }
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
  () => [props.step.step_id, props.step.video_url],
  () => {
    stopSpeech()
    startTimeoutCheck()
    if (store.voiceEnabled) speakStep()
  },
)

watch(
  () => store.lang,
  () => {
    stopSpeech()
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
