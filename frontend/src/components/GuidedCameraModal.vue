<template>
  <van-popup
    :show="show"
    teleport="body"
    position="bottom"
    round
    class="max-w-[440px] mx-auto"
    @update:show="onClose"
  >
    <div class="p-4 pb-6 bg-white space-y-3.5">
      <div class="flex items-start justify-between gap-2">
        <div>
          <h3 class="text-base font-bold text-zinc-900">
            {{ isUnboxing ? (store.lang === 'zh' ? '拍缺件/破损包装照留证' : 'Snap Missing/Damaged Box Photo') : (store.lang === 'zh' ? '对准接头拍一张质检照' : 'Take Connector Check Photo') }}
          </h3>
          <p class="text-xs text-zinc-500 mt-0.5">
            {{ store.lang === 'zh' ? '本地预检清晰度与亮度（糊片不耗流量）' : 'Local blur & brightness guard runs before upload' }}
          </p>
        </div>
        <button
          type="button"
          aria-label="Close"
          class="w-8 h-8 rounded-lg bg-stone-100 text-zinc-500 hover:bg-stone-200 flex items-center justify-center shrink-0"
          @click="onClose(false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Precision Optical Alignment Viewfinder + Mini Reference Angle -->
      <div class="relative w-full aspect-[4/3] rounded-2xl overflow-hidden bg-zinc-950 border border-stone-200 flex items-center justify-center">
        <video
          v-if="cameraActive"
          ref="videoEl"
          autoplay
          playsinline
          muted
          class="w-full h-full object-cover"
        />
        <div v-else class="text-center px-6 text-zinc-400 space-y-2">
          <div class="w-12 h-12 rounded-2xl bg-white/5 border border-white/10 mx-auto flex items-center justify-center">
            <Camera class="w-6 h-6 text-amber-400" />
          </div>
          <div class="text-xs leading-relaxed">
            {{ store.lang === 'zh' ? '点击下方拍摄或从相册选择接口近照' : 'Tap capture button below to inspect close-up' }}
          </div>
        </div>

        <!-- Mini Reference Angle Inset when photoCheck exists -->
        <div
          v-if="photoCheck?.pass_ref_img_url && !isUnboxing"
          class="absolute top-2.5 right-2.5 z-10 w-24 rounded-lg overflow-hidden border border-emerald-400/80 bg-zinc-950/90 shadow-md pointer-events-none"
        >
          <div class="text-[9px] font-mono font-bold text-center bg-emerald-600 text-white py-0.5">
            {{ store.lang === 'zh' ? '参考拍摄角度' : 'REF ANGLE' }}
          </div>
          <img :src="photoCheck.pass_ref_img_url" alt="" class="w-full h-14 object-cover" />
        </div>

        <!-- Adaptive CAD Alignment Reticle -->
        <svg class="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 400 300">
          <rect
            x="56"
            y="50"
            width="288"
            height="196"
            rx="14"
            fill="none"
            stroke="#38BDF8"
            stroke-width="2"
            stroke-dasharray="8 6"
          />
          <template v-if="photoCheck?.svg_mask_type === 'tube_connector_horizontal'">
            <rect x="88" y="120" width="90" height="60" rx="6" fill="none" stroke="#F59E0B" stroke-width="1.8" />
            <line x1="178" y1="130" x2="292" y2="130" stroke="#F59E0B" stroke-width="1.8" stroke-dasharray="4 3" />
            <line x1="178" y1="170" x2="292" y2="170" stroke="#F59E0B" stroke-width="1.8" stroke-dasharray="4 3" />
          </template>
          <circle v-else cx="200" cy="148" r="32" fill="none" stroke="#F59E0B" stroke-width="2" />
          <line x1="186" y1="148" x2="214" y2="148" stroke="#F59E0B" stroke-width="1.2" />
          <line x1="200" y1="134" x2="200" y2="162" stroke="#F59E0B" stroke-width="1.2" />
          <text x="200" y="274" text-anchor="middle" fill="#E4E4E7" font-size="11.5" font-weight="600">
            {{ store.lang === 'zh' ? '请将关键接口/卡扣对齐中心十字标线' : 'Align connector / part with center reticle' }}
          </text>
        </svg>
      </div>

      <!-- Quality guard / upload error feedback -->
      <div
        v-if="guardWarning"
        class="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 font-medium"
      >
        {{ guardWarning }}
      </div>
      <div
        v-if="uploadError"
        class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium"
      >
        {{ uploadError }}
      </div>

      <!-- Primary Camera / Upload Trigger -->
      <div class="grid grid-cols-2 gap-2.5">
        <button
          v-if="cameraActive"
          type="button"
          :disabled="uploading"
          class="col-span-2 h-13 rounded-xl bg-emerald-600 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-xs"
          @click="captureFromLiveVideo"
        >
          <Camera class="w-4 h-4" />
          <span>{{ uploading ? '...' : (store.lang === 'zh' ? '立即拍照并质检' : 'Capture & Inspect') }}</span>
        </button>

        <label
          v-else
          class="col-span-2 h-13 rounded-xl bg-zinc-900 text-white font-bold text-sm flex items-center justify-center gap-2 cursor-pointer shadow-xs"
        >
          <Camera class="w-4 h-4 text-amber-400" />
          <span>{{ uploading ? '...' : (store.lang === 'zh' ? '调用相机拍照 / 选图上传' : 'Take Photo / Choose Image') }}</span>
          <input
            type="file"
            accept="image/*,.heic,.heif"
            capture="environment"
            class="hidden"
            @change="onFilePicked"
          />
        </label>
      </div>

      <p class="text-[11px] text-zinc-400 text-center leading-tight">
        {{ store.lang === 'zh' ? '仅拍局部接口，勿拍人脸与快递面单；未成单照片 72h 自动销毁' : 'Capture connector only (no faces/shipping labels). Auto-purged in 72h.' }}
      </p>

      <!-- Evaluator / Demo Quick Simulator Strip (ONLY shown in explicit ?demo=1 or ?preview=1 mode) -->
      <div v-if="!isUnboxing && store.demoFixturesEnabled" class="pt-2.5 border-t border-stone-100 space-y-2">
        <div class="text-[11px] font-mono uppercase tracking-wider text-zinc-400">
          {{ store.lang === 'zh' ? '演示模式快捷模拟 (?demo=1 专属):' : 'Demo Fixtures (?demo=1 only):' }}
        </div>
        <div class="grid grid-cols-2 gap-1.5">
          <button
            type="button"
            class="px-2.5 py-2 rounded-lg text-[11px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200 hover:bg-emerald-100"
            @click="runDemoSimulation('pass')"
          >
            {{ store.lang === 'zh' ? 'PASS · 安装到位' : 'Sim PASS' }}
          </button>
          <button
            type="button"
            class="px-2.5 py-2 rounded-lg text-[11px] font-semibold bg-amber-50 text-amber-900 border border-amber-200 hover:bg-amber-100"
            @click="runDemoSimulation('fail_retry')"
          >
            {{ store.lang === 'zh' ? 'FAIL · 接口留缝隙' : 'Sim FAIL_RETRY' }}
          </button>
          <button
            type="button"
            class="px-2.5 py-2 rounded-lg text-[11px] font-semibold bg-blue-50 text-blue-800 border border-blue-200 hover:bg-blue-100"
            @click="runDemoSimulation('part_defect')"
          >
            {{ store.lang === 'zh' ? 'DEFECT · 签发补发口令' : 'Sim PART_DEFECT' }}
          </button>
          <button
            type="button"
            class="px-2.5 py-2 rounded-lg text-[11px] font-semibold bg-stone-100 text-zinc-700 border border-stone-200 hover:bg-stone-200"
            @click="runDemoSimulation('uncertain')"
          >
            {{ store.lang === 'zh' ? 'UNCERTAIN · 阈值降级' : 'Sim UNCERTAIN' }}
          </button>
        </div>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { Camera, X } from 'lucide-vue-next'
import { onBeforeUnmount, ref, watch } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { PhotoCheckConfig, StepInspectResponse } from '../types/guide'
import { apiInspectStep } from '../utils/api'
import { guardAndCompressImage } from '../utils/imageHeicExifGuard'

const props = defineProps<{
  show: boolean
  stepId: string
  spareSkuHint?: string | null
  isUnboxing?: boolean
  photoCheck?: PhotoCheckConfig | null
}>()

const emit = defineEmits<{
  (e: 'update:show', v: boolean): void
  (e: 'result', r: StepInspectResponse): void
}>()

const store = useGuideStore()
const videoEl = ref<HTMLVideoElement | null>(null)
const cameraActive = ref(false)
const uploading = ref(false)
const guardWarning = ref('')
const uploadError = ref('')
let stream: MediaStream | null = null

async function tryStartCamera() {
  if (!navigator.mediaDevices?.getUserMedia) return
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment' },
      audio: false,
    })
    cameraActive.value = true
    requestAnimationFrame(() => {
      if (videoEl.value && stream) {
        videoEl.value.srcObject = stream
      }
    })
  } catch {
    cameraActive.value = false
  }
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach((t) => t.stop())
    stream = null
  }
  cameraActive.value = false
}

function onClose(val: boolean) {
  if (!val) stopCamera()
  emit('update:show', val)
}

async function uploadCheckedFile(file: File, simulate?: string) {
  if (!store.product) return
  uploading.value = true
  guardWarning.value = ''
  uploadError.value = ''
  try {
    const res = await apiInspectStep(
      store.product.session_token,
      () => store.refreshSessionToken(),
      {
        stepId: props.stepId,
        lang: store.lang,
        file,
        spareSkuHint: props.spareSkuHint,
        simulate,
      },
    )
    stopCamera()
    emit('result', res)
    emit('update:show', false)
  } catch (err: unknown) {
    uploadError.value =
      err instanceof Error && err.message
        ? (store.lang === 'zh' ? '图片格式不支持或网络异常，请重试或换一张清晰近照' : 'Upload failed, please check image format and retry')
        : 'Upload failed'
  } finally {
    uploading.value = false
  }
}

async function onFilePicked(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return

  const checked = await guardAndCompressImage(file)
  if (!checked.ok) {
    if (checked.reason === 'TOO_DARK') {
      guardWarning.value =
        store.lang === 'zh'
          ? '光线不足：请开启手机闪光灯拍清接口后，点击上方“选图上传”。'
          : 'Too dark! Turn on your phone camera flash, take a clear photo, then select it here.'
    } else {
      guardWarning.value =
        store.lang === 'zh'
          ? '画面略模糊：请拿稳手机对准接头重新拍摄（未消耗识别额度）。'
          : 'Photo looks blurry. Please hold steady and retake.'
    }
    return
  }

  await uploadCheckedFile(checked.fileToUpload)
}

async function captureFromLiveVideo() {
  if (!videoEl.value) return
  const canvas = document.createElement('canvas')
  canvas.width = videoEl.value.videoWidth || 800
  canvas.height = videoEl.value.videoHeight || 600
  const ctx = canvas.getContext('2d')!
  ctx.drawImage(videoEl.value, 0, 0, canvas.width, canvas.height)
  const blob: Blob = await new Promise((r) => canvas.toBlob((b) => r(b!), 'image/jpeg', 0.85))
  const file = new File([blob], 'capture.jpg', { type: 'image/jpeg' })
  await uploadCheckedFile(file)
}

async function runDemoSimulation(mode: string) {
  const c = document.createElement('canvas')
  c.width = 640
  c.height = 480
  const ctx = c.getContext('2d')!
  ctx.fillStyle = mode === 'pass' ? '#DCFCE7' : mode === 'fail_retry' ? '#FEE2E2' : '#DBEAFE'
  ctx.fillRect(0, 0, 640, 480)
  ctx.fillStyle = '#18181B'
  ctx.font = 'bold 26px sans-serif'
  ctx.fillText(`Hardware Photo Capture (${mode.toUpperCase()})`, 56, 220)
  ctx.font = '18px monospace'
  ctx.fillText(`Step: ${props.stepId}`, 56, 265)
  const blob: Blob = await new Promise((r) => c.toBlob((b) => r(b!), 'image/jpeg', 0.88))
  await uploadCheckedFile(new File([blob], `sim_${mode}.jpg`, { type: 'image/jpeg' }), mode)
}

watch(
  () => props.show,
  (val) => {
    guardWarning.value = ''
    uploadError.value = ''
    if (val) tryStartCamera()
    else stopCamera()
  },
)

onBeforeUnmount(() => stopCamera())
</script>
