<template>
  <div class="rounded-2xl border p-4 space-y-3.5 bg-white shadow-xs" :class="borderClass">
    <div class="flex items-center justify-between gap-2">
      <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-bold" :class="badgeClass">
        <CheckCircle v-if="result.verdict === 'PASS'" class="w-3.5 h-3.5" />
        <XCircle v-else-if="result.verdict === 'FAIL_RETRY'" class="w-3.5 h-3.5" />
        <AlertCircle v-else class="w-3.5 h-3.5" />
        <span>{{ verdictTitle }}</span>
      </span>
      <span class="text-[11px] font-mono text-zinc-400 tabular-nums">
        {{
          result.degraded
            ? store.lang === 'zh'
              ? '客服人工核查'
              : store.lang === 'de'
                ? 'TEAM-PRÜFUNG'
                : 'HUMAN REVIEW'
            : `CONF ${Math.round(result.confidence * 100)}%`
        }}
      </span>
    </div>

    <p class="text-sm text-zinc-800 font-medium leading-relaxed">{{ result.reason }}</p>

    <!-- Single Key Observation Point -->
    <div
      v-if="photoConfig?.difference_highlight"
      class="p-3 rounded-xl bg-zinc-900 text-amber-300 text-xs font-semibold leading-snug"
    >
      {{ store.tText(photoConfig.difference_highlight) }}
    </div>

    <!-- Side-by-Side Reference Comparison -->
    <div class="grid grid-cols-2 gap-2.5">
      <div class="space-y-1.5">
        <div class="text-[11px] font-semibold text-zinc-500">
          {{ store.lang === 'zh' ? '您的实拍图' : 'Your Capture' }}
        </div>
        <img
          :src="result.proof_image_url"
          alt="Your upload"
          crossorigin="anonymous"
          class="w-full h-28 object-cover rounded-xl border border-stone-200 bg-stone-100"
        />
      </div>
      <div v-if="photoConfig" class="space-y-1.5">
        <div
          class="text-[11px] font-semibold flex items-center gap-1"
          :class="result.verdict === 'PASS' ? 'text-emerald-700' : 'text-red-700'"
        >
          <CheckCircle v-if="result.verdict === 'PASS'" class="w-3 h-3" />
          <XCircle v-else class="w-3 h-3" />
          <span>
            {{
              result.verdict === 'PASS'
                ? store.lang === 'zh'
                  ? '官方正确标准样'
                  : store.lang === 'de'
                    ? 'Referenz PASS'
                    : 'Reference PASS'
                : store.lang === 'zh'
                  ? '常见未到位示例'
                  : store.lang === 'de'
                    ? 'Häufiger Fehler'
                    : 'Common Defect'
            }}
          </span>
        </div>
        <img
          :src="result.verdict === 'PASS' ? photoConfig.pass_ref_img_url : photoConfig.fail_ref_img_url"
          alt="Reference sample"
          crossorigin="anonymous"
          class="w-full h-28 object-cover rounded-xl border border-stone-200 bg-stone-100"
        />
      </div>
    </div>

    <!-- Physical Re-verify Gate for Fluid / Fuel Joints -->
    <div
      v-if="result.verdict === 'PASS' && photoConfig?.physical_verify_tip"
      class="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 font-medium leading-snug"
    >
      {{ store.tText(photoConfig.physical_verify_tip).replace(/[✅]/g, '').trim() }}
    </div>

    <div class="text-xs font-medium text-zinc-600">{{ result.fix_action }}</div>

    <div v-if="issueErr" class="p-2.5 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
      {{ issueErr }}
    </div>

    <div class="flex gap-2">
      <button
        v-if="result.verdict === 'FAIL_RETRY' || result.verdict === 'UNCERTAIN'"
        type="button"
        class="flex-1 h-12 rounded-xl bg-zinc-900 text-white font-semibold text-sm flex items-center justify-center gap-1.5"
        @click="$emit('retake')"
      >
        <Camera class="w-4 h-4" />
        <span>
          {{
            store.lang === 'zh'
              ? '调整后重拍核验'
              : store.lang === 'de'
                ? 'Erneut fotografieren'
                : 'Retake Photo'
          }}
        </span>
      </button>
      <button
        v-if="result.verdict !== 'PASS'"
        type="button"
        :disabled="issuing"
        class="flex-1 h-12 rounded-xl bg-blue-600 text-white font-semibold text-sm flex items-center justify-center gap-1.5 shadow-xs disabled:opacity-50"
        @click="issueVoucher"
      >
        <span>
          {{
            issuing
              ? '...'
              : store.lang === 'zh'
                ? '领 4 位补发核销口令'
                : store.lang === 'de'
                  ? '4-stelligen Service-Code abrufen'
                  : 'Get 4-Char Support Code'
          }}
        </span>
        <ArrowRight class="w-4 h-4" />
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { AlertCircle, ArrowRight, Camera, CheckCircle, XCircle } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useGuideStore } from '../stores/useGuideStore'
import type { PhotoCheckConfig, StepInspectResponse } from '../types/guide'
import { apiIssueVoucher } from '../utils/api'
import { trackEvent } from '../utils/telemetryQueue'

const props = defineProps<{
  result: StepInspectResponse
  photoConfig?: PhotoCheckConfig | null
}>()
defineEmits<{ (e: 'retake'): void }>()

const store = useGuideStore()
const route = useRoute()
const router = useRouter()
const issuing = ref(false)
const issueErr = ref('')

const borderClass = computed(() => {
  if (props.result.verdict === 'PASS') return 'border-emerald-300'
  if (props.result.verdict === 'FAIL_RETRY') return 'border-red-300'
  return 'border-blue-300'
})

const badgeClass = computed(() => {
  if (props.result.verdict === 'PASS') return 'bg-emerald-50 text-emerald-800 border border-emerald-200'
  if (props.result.verdict === 'FAIL_RETRY') return 'bg-red-50 text-red-800 border border-red-200'
  return 'bg-blue-50 text-blue-800 border border-blue-200'
})

const verdictTitle = computed(() => {
  const l = store.lang
  if (l === 'de') {
    const de: Record<string, string> = {
      PASS: 'PASS · Anschluss geprüft',
      FAIL_RETRY: 'FAIL · Bitte anpassen & wiederholen',
      PART_DEFECT: 'PART DEFECT · Ersatzteil empfohlen',
      UNCERTAIN: 'UNCERTAIN · Näher fotografieren',
      MANUAL_EVIDENCE: 'EVIDENCE · Foto gespeichert',
    }
    return de[props.result.verdict] || props.result.verdict
  }
  if (l === 'en') {
    const en: Record<string, string> = {
      PASS: 'PASS · Verified Seated',
      FAIL_RETRY: 'FAIL · Adjust & Retake Photo',
      PART_DEFECT: 'PART DEFECT · Spare Recommended',
      UNCERTAIN: 'UNCERTAIN · Closer Shot or Support',
      MANUAL_EVIDENCE: 'EVIDENCE · Photo Saved',
    }
    return en[props.result.verdict] || props.result.verdict
  }
  const zh: Record<string, string> = {
    PASS: 'PASS · 核验通过',
    FAIL_RETRY: 'FAIL · 请按提示重插或重拍',
    PART_DEFECT: 'PART DEFECT · 确认小件异常',
    UNCERTAIN: 'UNCERTAIN · 建议重拍或交客服',
    MANUAL_EVIDENCE: 'EVIDENCE · 照片已留存',
  }
  return zh[props.result.verdict] || props.result.verdict
})

async function issueVoucher() {
  if (!store.product) return
  issuing.value = true
  issueErr.value = ''
  try {
    const voucher = await apiIssueVoucher(
      store.product.session_token,
      () => store.refreshSessionToken(),
      {
        inspectLogId: props.result.inspect_log_id,
        matchedSpareSku: props.result.matched_spare_sku,
        lang: store.lang,
      },
    )
    store.setCurrentVoucher(voucher)
    trackEvent('fault_diagnosis', 'VOUCHER_ISSUE')
    const q: Record<string, string> = {}
    if (route.query.demo === '1') q.demo = '1'
    if (route.query.preview === '1') q.preview = '1'
    router.push({ path: `/s/${store.product.short_code}/voucher`, query: q })
  } catch {
    issueErr.value = store.lang === 'zh' ? '生成凭证失败，请稍后重试。' : 'Failed to issue code, please retry.'
  } finally {
    issuing.value = false
  }
}
</script>
