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
        {{ result.degraded ? 'HUMAN REVIEW' : `CONF ${Math.round(result.confidence * 100)}%` }}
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
                ? store.lang === 'zh' ? '官方正确标准样' : 'Reference PASS'
                : store.lang === 'zh' ? '常见未到位示例' : 'Common Defect'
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
      {{ store.tText(photoConfig.physical_verify_tip) }}
    </div>

    <div class="text-xs font-medium text-zinc-600">{{ result.fix_action }}</div>

    <div class="flex gap-2">
      <button
        v-if="result.verdict === 'FAIL_RETRY' || result.verdict === 'UNCERTAIN'"
        type="button"
        class="flex-1 h-12 rounded-xl bg-zinc-900 text-white font-semibold text-sm flex items-center justify-center gap-1.5"
        @click="$emit('retake')"
      >
        <Camera class="w-4 h-4" />
        <span>{{ store.lang === 'zh' ? '调整后重拍核验' : 'Retake Photo' }}</span>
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
import { useRouter } from 'vue-router'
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
const router = useRouter()
const issuing = ref(false)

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
  const m: Record<string, string> = {
    PASS: 'PASS · 核验通过',
    FAIL_RETRY: 'FAIL · 请按提示重插或重拍',
    PART_DEFECT: 'PART DEFECT · 确认小件异常',
    UNCERTAIN: 'UNCERTAIN · 建议重拍或交客服',
    MANUAL_EVIDENCE: 'EVIDENCE · 照片已留存',
  }
  return m[props.result.verdict] || props.result.verdict
})

async function issueVoucher() {
  if (!store.product) return
  issuing.value = true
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
    store.currentVoucher = voucher
    trackEvent('fault_diagnosis', 'VOUCHER_ISSUE')
    router.push(`/s/${store.product.short_code}/voucher`)
  } finally {
    issuing.value = false
  }
}
</script>
