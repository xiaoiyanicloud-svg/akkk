<template>
  <div class="ak-grouped-list p-4 space-y-3.5">
    <!-- Deterministic Verdict Banner -->
    <div class="flex items-center justify-between gap-2">
      <span
        class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[8px] text-xs font-bold"
        :class="verdictStyle.badgeClass"
      >
        <component :is="verdictStyle.icon" class="w-3.5 h-3.5 shrink-0" />
        <span>{{ verdictStyle.title }}</span>
      </span>
      <span
        v-if="result.source === 'live_vlm' && result.confidence > 0"
        class="text-[11px] font-mono text-[#6B7280] tabular-nums"
      >
        {{ Math.round(result.confidence * 100) }}%
      </span>
      <span v-else class="text-[10.5px] font-mono text-[#9CA3AF]">
        {{ result.source === 'local_vision_gate' ? 'OPTIC CHECK' : 'REF CHECK' }}
      </span>
    </div>

    <!-- AI / Safe-Fallback Reason -->
    <p class="text-[13px] text-[#111827] leading-relaxed m-0 font-medium">
      {{ result.reason }}
    </p>

    <!-- Single Key Observation Point -->
    <div
      v-if="diffHighlightText"
      class="px-3 py-2.5 rounded-[10px] bg-[#F9FAFB] border border-[#EAECF0] border-l-[3px] border-l-[#111827] text-xs font-medium text-[#374151] leading-relaxed"
    >
      {{ diffHighlightText }}
    </div>

    <!-- Side-by-Side Zoomable Reference Comparison -->
    <div class="grid grid-cols-2 gap-2.5">
      <button
        type="button"
        class="text-left space-y-1.5 group cursor-pointer"
        @click="$emit('zoom-image', result.photo_url)"
      >
        <div class="text-[11px] font-semibold text-[#6B7280] flex items-center justify-between">
          <span>{{ store.lang === 'zh' ? '您的实拍图' : store.lang === 'de' ? 'Ihr Foto' : 'Your Capture' }}</span>
          <span class="text-[#2563EB] inline-flex items-center gap-0.5 text-[10px]">
            <ZoomIn class="w-3 h-3" />
            <span>{{ store.lang === 'zh' ? '放大' : 'Zoom' }}</span>
          </span>
        </div>
        <div class="relative rounded-[12px] overflow-hidden border border-[#EAECF0] bg-[#F5F6F8] h-28">
          <img
            :src="result.photo_url"
            alt=""
            class="w-full h-full object-cover"
          />
        </div>
      </button>

      <button
        v-if="passRefUrl"
        type="button"
        class="text-left space-y-1.5 group cursor-pointer"
        @click="$emit('zoom-image', passRefUrl)"
      >
        <div class="text-[11px] font-semibold text-[#6B7280] flex items-center justify-between">
          <span class="inline-flex items-center gap-1">
            <CheckCircle class="w-3 h-3 text-[#2563EB]" />
            <span>{{ store.lang === 'zh' ? '官方正确标准样' : store.lang === 'de' ? 'Referenzbild' : 'Reference PASS' }}</span>
          </span>
          <span class="text-[#2563EB] inline-flex items-center gap-0.5 text-[10px]">
            <ZoomIn class="w-3 h-3" />
            <span>{{ store.lang === 'zh' ? '放大' : 'Zoom' }}</span>
          </span>
        </div>
        <div class="relative rounded-[12px] overflow-hidden border border-[#EAECF0] bg-[#F5F6F8] h-28">
          <img
            :src="passRefUrl"
            alt=""
            class="w-full h-full object-cover"
          />
        </div>
      </button>
    </div>

    <!-- Interactive 10s Leak / Dry Observation Countdown Confirmation Bar -->
    <div
      v-if="physicalTipText"
      class="p-3 rounded-[12px] border border-[#EAECF0] space-y-2.5 transition"
      :class="timerEnded ? 'bg-emerald-50/70 border-emerald-200' : 'bg-[#FFFBF5] border-l-[3px] border-l-[#D97706]'"
    >
      <p class="text-xs text-[#374151] font-medium leading-relaxed m-0">
        {{ physicalTipText }}
      </p>

      <div v-if="countdownActive" class="space-y-1.5">
        <div class="flex items-center justify-between text-[11px] font-semibold text-[#D97706] tabular-nums">
          <span>
            {{
              store.lang === 'zh'
                ? '请按上方说明观察…'
                : store.lang === 'de'
                  ? 'Beobachtung läuft…'
                  : 'Observation in progress…'
            }}
          </span>
          <span class="font-mono font-bold">{{ countdownSeconds }}s</span>
        </div>
        <div class="h-1.5 w-full rounded-full bg-amber-100 overflow-hidden">
          <div
            class="h-full bg-[#D97706] rounded-full transition-all duration-300"
            :style="{ width: `${((10 - countdownSeconds) / 10) * 100}%` }"
          />
        </div>
      </div>

      <div v-else-if="timerEnded" class="flex items-center gap-1.5 text-xs font-bold text-emerald-700">
        <CheckCircle class="w-4 h-4 shrink-0" />
        <span>
          {{
            store.lang === 'zh'
              ? '10 秒已到，请亲自核对结果。不确定时先停止操作并联系店铺。'
              : store.lang === 'de'
                ? '10 Sekunden vorbei. Ergebnis bitte selbst prüfen.'
                : '10 seconds elapsed. Please check the result yourself.'
          }}
        </span>
      </div>

      <button
        v-else
        type="button"
        class="w-full h-9 rounded-[9px] bg-white border border-amber-300 text-[#92400E] hover:bg-amber-50 text-xs font-semibold flex items-center justify-center gap-1.5 cursor-pointer transition"
        @click="startObservation"
      >
        <Timer class="w-3.5 h-3.5" />
        <span>
          {{
            store.lang === 'zh'
              ? '开始 10 秒辅助计时'
              : store.lang === 'de'
                ? '10-Sekunden-Timer starten'
                : 'Start 10-second timer'
          }}
        </span>
      </button>
    </div>

    <div
      v-if="issueErr"
      class="px-3 py-2.5 rounded-[10px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C] font-medium"
    >
      {{ issueErr }}
    </div>

    <!-- Three-Way Closed-Loop Decision Buttons -->
    <div class="space-y-2 pt-0.5">
      <button
        type="button"
        class="w-full h-11 rounded-[12px] font-bold text-xs flex items-center justify-center gap-1.5 transition cursor-pointer"
        :class="
          result.verdict === 'FAIL_RETRY' || result.verdict === 'PART_DEFECT' || result.verdict === 'UNCERTAIN'
            ? 'bg-white border border-[#EAECF0] text-[#111827] hover:bg-[#F5F6F8]'
            : 'bg-[#111827] hover:bg-slate-800 text-white'
        "
        @click="$emit('confirm-pass')"
      >
        <CheckCircle class="w-4 h-4" />
        <span>
          {{
            store.lang === 'zh'
              ? '我已核对实际结果，继续'
              : store.lang === 'de'
                ? 'Ergebnis geprüft · Weiter'
                : 'I checked the result · Continue'
          }}
        </span>
      </button>

      <label v-if="canSubmit" class="flex gap-2 items-start text-xs leading-5">
        <input type="checkbox" :disabled="issuing" v-model="sharePhoto" />
        {{ store.lang==='zh'?'同意将本步照片及故障说明交给购买店铺核实，费用和补发待确认。':store.lang==='de'?'Foto und Hinweise zur Prüfung an den Verkäufer senden.':'Share this photo and issue with the seller for review.' }}
      </label>
      <div class="grid grid-cols-2 gap-2">
        <button
          type="button"
          class="h-11 rounded-[12px] font-semibold text-xs flex items-center justify-center gap-1.5 transition cursor-pointer"
          :class="
            result.verdict === 'FAIL_RETRY' || result.verdict === 'UNCERTAIN'
              ? 'bg-[#111827] text-white hover:bg-slate-800'
              : 'bg-white border border-[#EAECF0] hover:bg-[#F5F6F8] text-[#111827]'
          "
          @click="$emit('retake')"
        >
          <Camera class="w-3.5 h-3.5 shrink-0" />
          <span>
            {{
              store.lang === 'zh'
                ? '调整后重拍'
                : store.lang === 'de'
                  ? 'Neu aufnehmen'
                  : 'Retake Photo'
            }}
          </span>
        </button>

        <button
          type="button"
          v-if="canSubmit"
          :disabled="issuing || !sharePhoto"
          class="h-11 rounded-[12px] font-semibold text-xs flex items-center justify-center gap-1 transition disabled:opacity-50 cursor-pointer px-2"
          :class="
            result.verdict === 'PART_DEFECT'
              ? 'bg-[#111827] text-white hover:bg-slate-800'
              : 'bg-[#F5F6F8] border border-[#EAECF0] hover:bg-slate-100 text-[#111827]'
          "
          @click="issueClaim"
        >
          <span class="truncate">
            {{
              issuing
                ? '...'
                : store.lang === 'zh'
                  ? '请店铺核实'
                  : store.lang === 'de'
                    ? 'Prüfung anfordern'
                    : 'Ask seller'
            }}
          </span>
          <ArrowRight class="w-3.5 h-3.5 shrink-0" />
        </button>
        <button v-else type="button" class="min-h-14 rounded-xl border border-[#EAECF0] text-xs font-semibold"
          @click="router.push({ name: 'service', params: { shortCode: route.params.shortCode }, query: store.guideQuery(route.query) })">
          {{ serviceButton(store.lang) }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, ArrowRight, Camera, CheckCircle, Eye, ShieldAlert, Timer, ZoomIn } from 'lucide-vue-next'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { serviceButton } from '@shared/task-runner/legacyPresentation'
import { useGuideStore } from '../stores/useGuideStore'
import type { PhotoCheckConfig, StepPhotoCheckResult } from '../types/guide'
import { apiClaimEligibility, pendingClaim, apiCreateH5Claim } from '../utils/api'

const props = defineProps<{
  result: StepPhotoCheckResult
  photoConfig?: PhotoCheckConfig | null
}>()
defineEmits<{
  (e: 'retake'): void
  (e: 'confirm-pass'): void
  (e: 'zoom-image', url: string): void
}>()

const store = useGuideStore()
const route = useRoute()
const router = useRouter()
const issuing = ref(false)
const sharePhoto = ref(false)
const canSubmit = computed(() => route.query.preview !== '1' && store.product?.spares.some(sp =>
  sp.allow_free_claim === true && sp.sku?.trim() && (!props.result.matched_spare_sku || sp.sku === props.result.matched_spare_sku)))
const issueErr = ref('')

const countdownSeconds = ref(0)
const countdownActive = ref(false)
const timerEnded = ref(false)
let timerId: number | null = null

const diffHighlightText = computed(() => {
  if (props.result.difference_highlight) return props.result.difference_highlight
  if (props.photoConfig?.difference_highlight) return store.tText(props.photoConfig.difference_highlight)
  return ''
})

const physicalTipText = computed(() => {
  const raw =
    props.result.physical_verify_tip ||
    (props.photoConfig?.physical_verify_tip ? store.tText(props.photoConfig.physical_verify_tip) : '')
  return raw ? raw.replace(/[✅]/g, '').trim() : ''
})

const passRefUrl = computed(() => props.result.pass_ref_img_url || props.photoConfig?.pass_ref_img_url || '')

const verdictStyle = computed(() => {
  const l = store.lang
  switch (props.result.verdict) {
    case 'PASS':
      return {
        icon: CheckCircle,
        title: l === 'zh' ? '照片与示例相符，请以实物核对为准' : l === 'de' ? 'Foto ähnlich. Bitte selbst prüfen.' : 'Photo appears to match. Please verify.',
        badgeClass: 'bg-emerald-50 text-emerald-700',
      }
    case 'FAIL_RETRY':
      return {
        icon: AlertTriangle,
        title: l === 'zh' ? '与示例可能不符，请先核对或重拍' : l === 'de' ? 'Bitte prüfen oder erneut aufnehmen' : 'Check the item or retake',
        badgeClass: 'bg-amber-50 text-[#B45309]',
      }
    case 'PART_DEFECT':
      return {
        icon: ShieldAlert,
        title: l === 'zh' ? '疑似配件缺损 · 请店铺核实' : l === 'de' ? 'Teil prüfen lassen' : 'Possible defect · Ask seller',
        badgeClass: 'bg-[#FEF2F2] text-[#B91C1C]',
      }
    case 'UNCERTAIN':
      return {
        icon: AlertTriangle,
        title: l === 'zh' ? '画面不够清晰 · 建议补光重拍' : l === 'de' ? 'Foto unklar · Bitte neu aufnehmen' : 'Unclear Photo · Please Retake',
        badgeClass: 'bg-amber-50 text-[#B45309]',
      }
    default:
      return {
        icon: Eye,
        title: l === 'zh' ? '微距标图人工对照模式' : l === 'de' ? 'Manueller Referenz-Abgleich' : 'Manual Macro Comparison',
        badgeClass: 'bg-blue-50 text-[#2563EB]',
      }
  }
})

function clearCountdown() {
  if (timerId !== null) {
    clearInterval(timerId)
    timerId = null
  }
}

function startObservation() {
  clearCountdown()
  timerEnded.value = false
  countdownActive.value = true
  countdownSeconds.value = 10
  timerId = window.setInterval(() => {
    if (countdownSeconds.value <= 1) {
      clearCountdown()
      countdownSeconds.value = 0
      countdownActive.value = false
      timerEnded.value = true
    } else {
      countdownSeconds.value--
    }
  }, 1000)
}

watch(
  () => props.result.photo_url,
  () => {
    clearCountdown()
    sharePhoto.value = false
    countdownActive.value = false
    countdownSeconds.value = 0
    timerEnded.value = false
  },
)

onBeforeUnmount(() => {
  clearCountdown()
})

async function issueClaim() {
  if (!store.product || !canSubmit.value || issuing.value || !sharePhoto.value) return
  const product = store.product
  const original = props.result.photo_url
  issuing.value = true
  issueErr.value = ''
  try {
    const sku = props.result.matched_spare_sku || null
    const matchedSp = sku ? store.product.spares.find((s) => s.sku === sku) : null
    const partName =
      (matchedSp ? store.tText(matchedSp.name_i18n) : '') ||
      props.result.spare_name ||
      (store.lang === 'zh' ? '待核实配件' : 'Part for review')

    const ctx = {model_id:product.product_id,part_sku:sku,entry_code:typeof route.query.entry==='string'?route.query.entry:String(route.params.shortCode||product.product_id)}
    if (store.currentClaim || pendingClaim(ctx.model_id)) {
      await router.push({name:'parts',params:{shortCode:product.short_code},query:store.guideQuery(route.query)})
      return
    }
    await apiClaimEligibility(ctx,store.lang)
    if (store.product !== product || original !== props.result.photo_url || !sharePhoto.value) return
    const claim = await apiCreateH5Claim(
      {
        ...ctx, consent:sharePhoto.value,
        part_name: partName,
        part_sku: sku,
        fault_trace: props.result.fault_trace || props.result.step_id,
        photo_url: props.result.photo_url,
      },
      store.lang,
    )
    if (store.product !== product) return
    store.setCurrentClaim(claim)
    const q = store.guideQuery(route.query, { code: claim.code })
    router.push({ path: `/s/${store.product.short_code}/voucher`, query: q })
  } catch (err: unknown) {
    issueErr.value = pendingClaim(product.product_id)
      ? (store.lang==='zh'?'提交状态未知，请先回原订单联系店铺核实。':'Please confirm the request with your seller first.')
      : err instanceof Error && err.message
        ? err.message
        : store.lang === 'zh'
          ? '生成凭证失败，请稍后重试。'
          : 'Failed to issue code, please retry.'
  } finally {
    issuing.value = false
  }
}
</script>
