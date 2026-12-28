<template>
  <van-popup
    :show="show"
    teleport="body"
    position="bottom"
    round
    class="max-w-[430px] mx-auto rounded-t-2xl!"
    :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
    @update:show="onClose"
  >
    <!-- MODE A: Streamlined 3-Block Spare Part Photo Application Modal -->
    <div
      v-if="isSpareApplyMode"
      class="p-4 pb-[calc(14px+env(safe-area-inset-bottom))] bg-white space-y-4 max-h-[88vh] overflow-y-auto"
    >
      <div class="flex items-center justify-between gap-2">
        <h3 class="text-[15px] font-bold text-[#111827] m-0">
          {{
            store.lang === 'zh'
              ? '申请补件核实'
              : store.lang === 'de'
                ? 'Ersatzteil prüfen lassen'
                : 'Request a part review'
          }}
        </h3>
        <button
          type="button"
          aria-label="Close"
          class="w-8 h-8 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 transition cursor-pointer"
          @click="onClose(false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Block 1: Select Spare Part -->
      <div class="space-y-2">
        <div class="text-xs font-bold text-[#111827]">
          {{ store.lang === 'zh' ? '1. 选择配件' : store.lang === 'de' ? '1. Teil wählen' : '1. Select Part' }}
        </div>
        <div class="space-y-1.5">
          <button
            v-for="sp in spareOptions"
            :key="sp.sku || '__OTHER__'"
            type="button"
            class="w-full px-3 py-2.5 rounded-[12px] border text-left text-xs font-semibold flex items-center justify-between gap-2 transition cursor-pointer"
            :class="
              selectedSpareSku === sp.sku
                ? 'border-[#111827] bg-[#F5F6F8] text-[#111827]'
                : 'border-[#EAECF0] bg-white text-[#374151] hover:bg-[#F5F6F8]/60'
            "
             :disabled="uploading" @click="selectedSpareSku = sp.sku"
          >
            <span class="truncate">{{ sp.label }}</span>
            <Check
              v-if="selectedSpareSku === sp.sku"
              class="w-4 h-4 text-[#111827] shrink-0 stroke-[2.5]"
            />
          </button>
        </div>
      </div>

      <!-- Block 2: Upload Site Photo (Required) -->
      <div class="space-y-2">
        <div class="text-xs font-bold text-[#111827]">
          {{
            store.lang === 'zh'
              ? '2. 上传现场照片（必填）'
              : store.lang === 'de'
                ? '2. Foto hochladen (Pflicht)'
                : '2. Upload Photo (Required)'
          }}
        </div>

        <div
          v-if="stagedPreviewUrl"
          class="relative w-full h-40 rounded-[14px] overflow-hidden border border-[#EAECF0] bg-[#F5F6F8]"
        >
          <img
            :src="stagedPreviewUrl"
            alt=""
            class="w-full h-full object-contain"
          />
          <button
            type="button"
            aria-label="Remove photo"
            class="absolute top-2 right-2 w-7 h-7 rounded-full bg-[#111827]/80 text-white hover:bg-[#111827] flex items-center justify-center transition cursor-pointer"
            @click="clearStaged"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <label
          v-else
          class="flex flex-col items-center justify-center gap-2 w-full h-36 rounded-[14px] border-2 border-dashed border-[#D1D5DB] bg-[#F9FAFB] hover:border-[#111827] cursor-pointer transition"
        >
          <Camera class="w-7 h-7 text-[#6B7280]" />
          <span class="text-xs font-medium text-[#6B7280] px-4 text-center">
            {{
              store.lang === 'zh'
                ? '拍摄损坏或少件位置（必填，≤ 2MB）'
                : store.lang === 'de'
                  ? 'Fehl- oder Defektstelle fotografieren (Pflicht)'
                  : 'Capture damaged or missing part (Required, ≤ 2MB)'
            }}
          </span>
          <input
            type="file"
            accept="image/*,.heic,.heif"
            class="hidden"
            @change="onFilePicked"
          />
        </label>
      </div>

      <!-- Block 3: Optional Note / Fault Trace -->
      <div class="space-y-2">
        <div class="text-xs font-bold text-[#111827]">
          {{
            store.lang === 'zh'
              ? '3. 补充说明（选填）'
              : store.lang === 'de'
                ? '3. Hinweis (Optional)'
                : '3. Note (Optional)'
          }}
        </div>
        <input
          v-model="noteText"
          type="text"
          :placeholder="
            store.lang === 'zh'
              ? '如：开箱少蓝色卡扣 / 接口处裂纹'
              : store.lang === 'de'
                ? 'z.B. Clip fehlt beim Auspacken'
                : 'e.g. Missing blue clip in box'
          "
          class="w-full h-11 px-3.5 rounded-[12px] bg-[#F5F6F8] border border-[#EAECF0] text-xs text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:bg-white focus:border-[#111827] transition"
        />
      </div>

      <div
        v-if="guardWarning"
        class="p-3 rounded-[10px] bg-[#FFFBF5] border border-[#EAECF0] border-l-[3px] border-l-[#D97706] space-y-2"
      >
        <div class="text-xs text-[#374151] font-medium">{{ guardWarning }}</div>
        <div class="grid grid-cols-2 gap-2">
          <label class="h-9 rounded-[8px] bg-[#111827] text-white text-[11px] font-semibold flex items-center justify-center gap-1 cursor-pointer">
            <Flashlight class="w-3.5 h-3.5" />
            <span>{{ store.lang === 'zh' ? '系统相机开闪光灯拍' : 'Flash Camera' }}</span>
            <input type="file" accept="image/*,.heic,.heif" capture="environment" class="hidden" @change="onFilePicked" />
          </label>
          <label class="h-9 rounded-[8px] bg-white border border-[#EAECF0] text-[#111827] text-[11px] font-semibold flex items-center justify-center gap-1 cursor-pointer">
            <ImagePlus class="w-3.5 h-3.5 text-[#2563EB]" />
            <span>{{ store.lang === 'zh' ? '从相册选图' : 'From Gallery' }}</span>
            <input type="file" accept="image/*,.heic,.heif" class="hidden" @change="onFilePicked" />
          </label>
        </div>
      </div>

      <div
        v-if="uploadError"
        class="px-3 py-2.5 rounded-[10px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C] font-medium"
      >
        {{ uploadError }}
      </div>

      <div v-if="unresolved" class="space-y-2 text-sm" role="alert">
        <p>{{ store.lang==='zh'?'申请结果未确认，请回原订单联系店铺，不要重复提交。':store.lang==='de'?'Status unklar. Bitte zuerst beim Händler nachfragen.':'Status unknown. Contact the seller before resubmitting.' }}</p>
        <label><input type="checkbox" v-model="shopChecked"/> {{ store.lang==='zh'?'店铺已确认没有收到申请':store.lang==='de'?'Händler bestätigt fehlenden Antrag':'Seller confirmed no request was received' }}</label>
        <button type="button" class="block text-blue-600 disabled:opacity-50" :disabled="!shopChecked" @click="resumeAfterCheck">{{ store.lang==='zh'?'重新核对':store.lang==='de'?'Erneut prüfen':'Review again' }}</button>
      </div>
      <label v-else class="flex items-start gap-2 text-xs leading-5">
        <input v-model="consent" :disabled="uploading" type="checkbox" class="mt-1"/>
        {{ store.lang==='zh'?'同意将这张照片和本次说明提交给购买店铺核实。是否补发及费用由店铺确认。':store.lang==='de'?'Foto und Hinweise zur Prüfung an den Verkäufer senden. Kosten und Versand sind noch offen.':'Share this photo and note with the seller for review. Shipping and costs require confirmation.' }}
      </label>
      <button
        type="button"
        :disabled="!stagedFile || uploading || !consent || unresolved"
        class="w-full h-12 rounded-[12px] font-bold text-sm flex items-center justify-center transition"
        :class="
          !stagedFile || uploading || !consent || unresolved
            ? 'bg-[#E5E7EB] text-[#9CA3AF] cursor-not-allowed'
            : 'bg-[#111827] hover:bg-slate-800 text-white active:scale-[0.99] cursor-pointer'
        "
        @click="submitStagedPhoto"
      >
        <span>
          {{
            uploading
              ? '...'
              : store.lang === 'zh'
                ? '提交并生成核销口令'
                : store.lang === 'de'
                  ? 'Absenden & Service-Code erstellen'
                  : 'Submit & Get Support Code'
          }}
        </span>
      </button>

      <p class="text-[11px] text-[#9CA3AF] text-center m-0">
        {{ privacyHint }}
      </p>
    </div>

    <!-- MODE B: Step Connector Fit-Check Camera Viewfinder + Real AI Visual Inspect -->
    <div v-else class="p-4 pb-[calc(18px+env(safe-area-inset-bottom))] bg-white space-y-3.5 max-h-[88vh] overflow-y-auto">
      <div class="flex items-center justify-between gap-2">
        <h3 class="text-[15px] font-bold text-[#111827] m-0">
          {{ store.lang === 'zh' ? '对准接头拍一张质检照' : 'Take Connector Check Photo' }}
        </h3>
        <button
          type="button"
          aria-label="Close"
          class="w-8 h-8 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 transition cursor-pointer"
          @click="onClose(false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Precision Optical Alignment Viewfinder / Staged Photo Preview -->
      <div class="relative w-full aspect-[4/3] rounded-[14px] overflow-hidden bg-[#111827] border border-[#EAECF0] flex items-center justify-center">
        <img
          v-if="stagedPreviewUrl"
          :src="stagedPreviewUrl"
          alt=""
          class="w-full h-full object-contain bg-[#111827]"
        />
        <video
          v-else-if="cameraActive"
          ref="videoEl"
          autoplay
          playsinline
          muted
          class="w-full h-full object-cover"
        />
        <div v-else class="text-center px-6 text-slate-300 space-y-2">
          <div class="w-12 h-12 rounded-2xl bg-white/5 border border-white/10 mx-auto flex items-center justify-center">
            <Camera class="w-6 h-6 text-[#2563EB]" />
          </div>
          <div class="text-xs leading-relaxed">
            {{
              store.lang === 'zh'
                ? '请拍一张接口近照，或从相册选图上传核验'
                : 'Take a close-up photo or choose an image to verify'
            }}
          </div>
        </div>

        <!-- Mini Reference Angle Inset when photoCheck exists -->
        <div
          v-if="!stagedPreviewUrl && photoCheck?.pass_ref_img_url"
          class="absolute top-2.5 right-2.5 z-10 w-24 rounded-lg overflow-hidden border border-white/25 bg-[#111827]/90 pointer-events-none"
        >
          <div class="text-[9px] font-mono font-bold text-center bg-[#111827] text-white py-0.5">
            {{ store.lang === 'zh' ? '参考角度' : 'REF ANGLE' }}
          </div>
          <img :src="photoCheck.pass_ref_img_url" alt="" class="w-full h-14 object-cover" />
        </div>

        <!-- Adaptive CAD Alignment Reticle -->
        <svg
          v-if="!stagedPreviewUrl"
          class="absolute inset-0 w-full h-full pointer-events-none"
          viewBox="0 0 400 300"
        >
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

        <!-- Real-Time AI Visual Inspection Progress Overlay -->
        <div
          v-if="inspecting"
          class="absolute inset-0 z-20 bg-[#111827]/78 backdrop-blur-xs flex flex-col items-center justify-center gap-2.5 text-white px-4 text-center"
        >
          <Loader2 class="w-7 h-7 text-[#38BDF8] animate-spin" />
          <div class="text-xs font-bold">
            {{ store.lang === 'zh' ? '正在进行 AI 视觉核验...' : 'Running AI visual inspection...' }}
          </div>
        </div>

        <!-- Staged File Ready Badge -->
        <div
          v-if="stagedFile && !inspecting"
          class="absolute bottom-2.5 left-2.5 px-2.5 py-1 rounded-[8px] bg-[#111827]/85 text-white text-[10px] font-mono"
        >
          {{ Math.max(1, Math.round(stagedFile.size / 1024)) }} KB · READY
        </div>
      </div>

      <!-- Quality guard with Dual Flash/Gallery Fallback -->
      <div
        v-if="guardWarning"
        class="p-3 rounded-[10px] bg-[#FFFBF5] border border-[#EAECF0] border-l-[3px] border-l-[#D97706] space-y-2"
      >
        <div class="text-xs text-[#374151] font-medium">{{ guardWarning }}</div>
        <div class="grid grid-cols-2 gap-2">
          <label class="h-9 rounded-[8px] bg-[#111827] text-white text-[11px] font-semibold flex items-center justify-center gap-1 cursor-pointer">
            <Flashlight class="w-3.5 h-3.5" />
            <span>{{ store.lang === 'zh' ? '系统相机开闪光灯拍' : 'Flash Camera' }}</span>
            <input type="file" accept="image/*,.heic,.heif" capture="environment" class="hidden" @change="onFilePicked" />
          </label>
          <label class="h-9 rounded-[8px] bg-white border border-[#EAECF0] text-[#111827] text-[11px] font-semibold flex items-center justify-center gap-1 cursor-pointer">
            <ImagePlus class="w-3.5 h-3.5 text-[#2563EB]" />
            <span>{{ store.lang === 'zh' ? '从相册选图' : 'From Gallery' }}</span>
            <input type="file" accept="image/*,.heic,.heif" class="hidden" @change="onFilePicked" />
          </label>
        </div>
      </div>

      <div
        v-if="uploadError"
        class="px-3 py-2.5 rounded-[10px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C] font-medium"
      >
        {{ uploadError }}
      </div>

      <!-- Capture / Pick Controls + Submit CTA -->
      <div class="space-y-2">
        <div v-if="stagedFile" class="grid grid-cols-2 gap-2">
          <label class="h-11 rounded-[12px] border border-[#EAECF0] bg-[#F5F6F8] hover:bg-slate-100 text-[#111827] font-semibold text-xs flex items-center justify-center gap-1.5 cursor-pointer transition">
            <RotateCcw class="w-3.5 h-3.5" />
            <span>{{ store.lang === 'zh' ? '重拍 / 重选' : 'Retake' }}</span>
            <input
              type="file"
              accept="image/*,.heic,.heif"
              class="hidden"
              @change="onFilePicked"
            />
          </label>
          <button
            type="button"
            :disabled="uploading || inspecting"
            class="h-11 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-xs flex items-center justify-center gap-1.5 disabled:opacity-50 transition cursor-pointer"
            @click="submitStagedPhoto"
          >
            <Loader2 v-if="uploading || inspecting" class="w-4 h-4 animate-spin" />
            <Check v-else class="w-4 h-4" />
            <span>
              {{
                inspecting
                  ? (store.lang === 'zh' ? 'AI 核验中...' : 'Inspecting...')
                  : uploading
                    ? (store.lang === 'zh' ? '上传中...' : 'Uploading...')
                    : (store.lang === 'zh' ? '提交 AI 视觉核验' : 'Submit & Inspect')
              }}
            </span>
          </button>
        </div>

        <template v-else>
          <div class="grid grid-cols-2 gap-2">
            <button
              v-if="cameraActive"
              type="button"
              :disabled="uploading"
              class="h-11 rounded-[12px] bg-[#111827] text-white font-bold text-xs flex items-center justify-center gap-1.5 cursor-pointer"
              @click="captureFromLiveVideo"
            >
              <Camera class="w-4 h-4" />
              <span>{{ store.lang === 'zh' ? '拍照取景' : 'Snap Photo' }}</span>
            </button>
            <label
              v-else
              class="h-11 rounded-[12px] border border-[#EAECF0] bg-[#F5F6F8] hover:bg-slate-100 text-[#111827] font-bold text-xs flex items-center justify-center gap-1.5 cursor-pointer transition"
            >
              <Flashlight class="w-4 h-4 text-[#2563EB]" />
              <span>{{ store.lang === 'zh' ? '相机拍（可开闪光）' : 'Take Photo' }}</span>
              <input
                type="file"
                accept="image/*,.heic,.heif"
                capture="environment"
                class="hidden"
                @change="onFilePicked"
              />
            </label>
            <label class="h-11 rounded-[12px] border border-[#EAECF0] bg-[#F5F6F8] hover:bg-slate-100 text-[#111827] font-bold text-xs flex items-center justify-center gap-1.5 cursor-pointer transition">
              <ImagePlus class="w-4 h-4 text-[#2563EB]" />
              <span>{{ store.lang === 'zh' ? '从相册选图' : 'From Gallery' }}</span>
              <input
                type="file"
                accept="image/*,.heic,.heif"
                class="hidden"
                @change="onFilePicked"
              />
            </label>
          </div>

          <button
            type="button"
            disabled
            class="w-full h-11 rounded-[12px] bg-[#E5E7EB] text-[#9CA3AF] font-bold text-xs flex items-center justify-center gap-1.5 cursor-not-allowed transition"
          >
            <span>{{ store.lang === 'zh' ? '请先上传现场实拍图后再提交' : 'Upload a real photo to submit' }}</span>
          </button>
        </template>
      </div>

      <p class="text-[11px] text-[#9CA3AF] text-center m-0">
        {{ privacyHint }}
      </p>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { Camera, Check, Flashlight, ImagePlus, Loader2, RotateCcw, X } from 'lucide-vue-next'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5ClaimTicket, PhotoCheckConfig, StepPhotoCheckResult } from '../types/guide'
import { useRoute } from 'vue-router'
import { apiClaimEligibility, pendingClaim, clearPendingClaim, apiCreateH5Claim, apiInspectStepPhoto, apiUploadH5Photo } from '../utils/api'
import { compressCanvasToJpegFile, guardAndCompressImage } from '../utils/imageHeicExifGuard'

const props = defineProps<{
  show: boolean
  stepId: string
  spareSkuHint?: string | null
  isUnboxing?: boolean
  photoCheck?: PhotoCheckConfig | null
  faultContext?: string | null
  faultId?: string | null
}>()

const emit = defineEmits<{
  (e: 'update:show', v: boolean): void
  (e: 'claimed', ticket: H5ClaimTicket): void
  (e: 'uploaded', result: StepPhotoCheckResult): void
}>()

const store = useGuideStore()
const route = useRoute()
const consent = ref(false)
const unresolved = ref(false)
const shopChecked = ref(false)
function resumeAfterCheck() {
  if (!shopChecked.value || !store.product) return
  clearPendingClaim(store.product.product_id)
  unresolved.value = shopChecked.value = consent.value = false
  uploadError.value = ''
}
const videoEl = ref<HTMLVideoElement | null>(null)
const cameraActive = ref(false)
const uploading = ref(false)
const inspecting = ref(false)
const guardWarning = ref('')
const uploadError = ref('')
const stagedFile = ref<File | null>(null)
const stagedPreviewUrl = ref('')
const selectedSpareSku = ref('')
const noteText = ref('')
let stream: MediaStream | null = null

const isSpareApplyMode = computed(() => Boolean(props.isUnboxing || !props.photoCheck?.enabled))

const privacyHint = computed(() => {
  if (store.lang === 'zh') return '仅拍局部接口，勿拍人脸/面单，72h 自动销毁'
  if (store.lang === 'de') return 'Nur Bauteil fotografieren, keine Gesichter/Etiketten, 72h Auto-Löschung'
  return 'Photo local joint only (no faces/shipping labels) · Auto-deleted after 72h'
})

const spareOptions = computed(() => {
  const list = (store.product?.spares || [])
    .filter((sp) => sp.allow_free_claim === true)
    .map((sp) => ({
      sku: sp.sku,
      label: store.tText(sp.name_i18n) || sp.sku,
    }))
  list.push({
    sku: '',
    label:
      store.lang === 'zh'
        ? '其他配件 / 不确定'
        : store.lang === 'de'
          ? 'Anderes Teil / Unklar'
          : 'Other Part / Not Sure',
  })
  return list
})

watch([selectedSpareSku, noteText, stagedFile], () => { consent.value = false })
function clearStaged() {
  if (stagedPreviewUrl.value && stagedPreviewUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(stagedPreviewUrl.value)
  }
  stagedFile.value = null
  stagedPreviewUrl.value = ''
}

let sessionGen = 0
let isMounted = true

async function tryStartCamera() {
  if (!navigator.mediaDevices?.getUserMedia) return
  const gen = sessionGen
  try {
    const media = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment' },
      audio: false,
    })
    if (!props.show || !isMounted || gen !== sessionGen) {
      media.getTracks().forEach((t) => t.stop())
      return
    }
    stream = media
    cameraActive.value = true
    requestAnimationFrame(() => {
      if (videoEl.value && stream && gen === sessionGen) {
        videoEl.value.srcObject = stream
      }
    })
  } catch {
    cameraActive.value = false
  }
}

function stopCamera() {
  sessionGen++
  if (stream) {
    stream.getTracks().forEach((t) => t.stop())
    stream = null
  }
  cameraActive.value = false
}

function onClose(val: boolean) {
  if (!val) {
    stopCamera()
    clearStaged()
  }
  emit('update:show', val)
}

function resolveSelectedPartName(): string {
  const chosenSku = selectedSpareSku.value
  if (chosenSku) {
    const matched = store.product?.spares.find(
      (sp) => sp.sku === chosenSku && sp.allow_free_claim === true,
    )
    if (matched) {
      return store.tText(matched.name_i18n) || matched.sku
    }
  }
  return store.lang === 'zh'
    ? '其他配件 / 详见实拍图'
    : store.lang === 'de'
      ? 'Ersatzteil (siehe Foto)'
      : 'Replacement Part (See Photo)'
}

async function uploadCheckedFile(file: File) {
  if (!store.product || uploading.value || inspecting.value) return
  const gen = sessionGen
  const product = store.product
  const sku = selectedSpareSku.value
  const claimMode = isSpareApplyMode.value
  const ctx = {model_id:product.product_id,part_sku:sku || null,
    entry_code:typeof route.query.entry==='string'?route.query.entry:String(route.params.shortCode || product.product_id)}
  if (claimMode && (!consent.value || unresolved.value)) return
  uploading.value = true
  inspecting.value = false
  guardWarning.value = ''
  uploadError.value = ''
  try {
    if (claimMode) await apiClaimEligibility(ctx, store.lang)
    if (gen !== sessionGen || !props.show || store.product !== product || sku !== selectedSpareSku.value) return
    const uploaded = await apiUploadH5Photo(file, store.lang)
    if (gen !== sessionGen || !props.show || store.product !== product || sku !== selectedSpareSku.value) return
    const partName = resolveSelectedPartName()
    const traceParts = [props.faultId || props.faultContext || '', noteText.value.trim()].filter(Boolean)
    const faultTrace = traceParts.length ? traceParts.join(' | ') : props.stepId

    if (isSpareApplyMode.value) {
      const claim = await apiCreateH5Claim(
        {
          ...ctx, consent: consent.value, part_name: partName,
          fault_trace: faultTrace,
          photo_url: uploaded.photo_url,
        },
        store.lang,
      )
      if (store.product !== product) return
      store.setCurrentClaim(claim)
      if (gen !== sessionGen || !props.show) return
      stopCamera()
      clearStaged()
      emit('claimed', claim)
      emit('update:show', false)
      return
    }

    uploading.value = false
    inspecting.value = true
    let inspectRes
    try {
      inspectRes = await apiInspectStepPhoto({
        model_id: store.product.product_id,
        step_id: props.stepId,
        photo_url: uploaded.photo_url,
        batch_code: store.activeBatch?.batch_code || null,
        guide_id: store.activeBatch?.guide_id || null,
        lang: store.lang,
      })
    } catch {
      inspectRes = {
        verdict: 'MANUAL_EVIDENCE' as const,
        confidence: 0,
        key_part_visible: true,
        reason:
          store.lang === 'zh'
            ? '已切换为微距标图人工对照模式：请对比下方标准样图并完成防漏确认。'
            : 'Switched to manual comparison mode. Please compare with the PASS sample below.',
        matched_spare_sku: null,
        source: 'manual_fallback' as const,
        quality_flag: 'OK' as const,
        difference_highlight: props.photoCheck ? store.tText(props.photoCheck.difference_highlight) : null,
        physical_verify_tip: props.photoCheck?.physical_verify_tip
          ? store.tText(props.photoCheck.physical_verify_tip)
          : null,
        pass_ref_img_url: props.photoCheck?.pass_ref_img_url || null,
        fail_ref_img_url: props.photoCheck?.fail_ref_img_url || null,
      }
    }

    stopCamera()
    clearStaged()
    emit('uploaded', {
      ...inspectRes,
      photo_url: uploaded.photo_url,
      step_id: props.stepId,
      spare_name: partName,
      fault_trace: faultTrace,
    })
    emit('update:show', false)
  } catch (err: unknown) {
    if (gen !== sessionGen || store.product !== product) return
    if (claimMode && pendingClaim(product.product_id)) { unresolved.value = true; return }
    uploadError.value =
      err instanceof Error && err.message
        ? err.message
        : store.lang === 'zh'
          ? '图片上传或生成口令失败，请重试'
          : 'Upload failed, please check image format and retry'
  } finally {
    uploading.value = false
    inspecting.value = false
  }
}

async function submitStagedPhoto() {
  if (!stagedFile.value) {
    guardWarning.value =
      store.lang === 'zh'
        ? '请先拍摄或上传一张现场实拍图，再提交。'
        : store.lang === 'de'
          ? 'Bitte laden Sie zuerst ein Foto hoch.'
          : 'Please take or upload a photo before submitting.'
    return
  }
  await uploadCheckedFile(stagedFile.value)
}

async function onFilePicked(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return

  const gen = sessionGen
  guardWarning.value = ''
  uploadError.value = ''
  const checked = await guardAndCompressImage(file)
  if (!props.show || !isMounted || gen !== sessionGen) {
    return
  }
  if (!checked.ok) {
    if (checked.reason === 'TOO_DARK') {
      guardWarning.value =
        store.lang === 'zh'
          ? '光线不足：请用下方「系统相机开闪光灯拍」拍清接口后再传。'
          : store.lang === 'de'
            ? 'Zu dunkel! Nutzen Sie die Blitz-Kamera unten für ein helles Foto.'
            : 'Too dark! Use the Flash Camera button below to take a bright photo.'
    } else {
      guardWarning.value =
        store.lang === 'zh'
          ? '画面略模糊：请拿稳手机对准接头重拍或从相册重选清晰照。'
          : store.lang === 'de'
            ? 'Foto unscharf. Bitte ruhig halten und erneut aufnehmen.'
            : 'Photo looks blurry. Please hold steady and retake.'
    }
    return
  }

  if (checked.fileToUpload.size > 2 * 1024 * 1024) {
    guardWarning.value =
      store.lang === 'zh'
        ? '图片体积超过 2MB，请重新拍摄或裁剪后上传。'
        : store.lang === 'de'
          ? 'Bild überschreitet 2 MB. Bitte neu aufnehmen.'
          : 'Image exceeds 2MB limit.'
    return
  }

  stopCamera()
  clearStaged()
  stagedFile.value = checked.fileToUpload
  stagedPreviewUrl.value = checked.previewDataUrl || URL.createObjectURL(checked.fileToUpload)
}

async function captureFromLiveVideo() {
  if (!videoEl.value) return
  guardWarning.value = ''
  uploadError.value = ''

  const rawW = videoEl.value.videoWidth || 800
  const rawH = videoEl.value.videoHeight || 600
  const scale = Math.min(1, 1280 / Math.max(rawW, rawH))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(rawW * scale))
  canvas.height = Math.max(1, Math.round(rawH * scale))
  const ctx = canvas.getContext('2d')!
  ctx.drawImage(videoEl.value, 0, 0, canvas.width, canvas.height)

  const { file, dataUrl } = await compressCanvasToJpegFile(canvas, 'capture.jpg')
  clearStaged()
  stagedFile.value = file
  stagedPreviewUrl.value = dataUrl
}

watch(
  () => props.show,
  (val) => {
    guardWarning.value = ''
    uploadError.value = ''
    if (val) {
      sessionGen++
      consent.value = shopChecked.value = false
      unresolved.value = pendingClaim(store.product?.product_id || '')
      clearStaged()
      const eligibleSkus = new Set(spareOptions.value.map((o) => o.sku).filter(Boolean))
      if (props.spareSkuHint === null) {
        selectedSpareSku.value = ''
      } else if (props.spareSkuHint && eligibleSkus.has(props.spareSkuHint)) {
        selectedSpareSku.value = props.spareSkuHint
      } else {
        selectedSpareSku.value = ''
      }
      noteText.value = ''
      if (!isSpareApplyMode.value) {
        tryStartCamera()
      }
    } else {
      stopCamera()
      clearStaged()
    }
  },
)

onBeforeUnmount(() => {
  isMounted = false
  stopCamera()
  clearStaged()
})
</script>
