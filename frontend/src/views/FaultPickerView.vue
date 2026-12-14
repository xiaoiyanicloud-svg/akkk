<template>
  <div v-if="store.product && store.activeBatch" class="p-4 space-y-4 pb-16">
    <div class="space-y-1">
      <div class="text-[11px] font-mono uppercase tracking-wider text-zinc-400">DIAGNOSTICS · ERROR TRIAGE</div>
      <h2 class="text-lg font-bold text-zinc-900 tracking-tight">{{ t('fault.title') }}</h2>
    </div>

    <!-- Hardware Indicator / Symptom Matrix -->
    <div class="space-y-2.5">
      <button
        v-for="fc in store.activeBatch.content.fault_cards"
        :key="fc.fault_id"
        type="button"
        class="w-full p-3.5 rounded-2xl border text-left flex items-center gap-3.5 transition bg-white"
        :class="
          selectedFaultId === fc.fault_id
            ? 'border-zinc-900 ring-1 ring-zinc-900'
            : 'border-stone-200 hover:border-zinc-400'
        "
        @click="selectFault(fc.fault_id)"
      >
        <div class="w-14 h-14 rounded-xl bg-zinc-900 flex flex-col items-center justify-center shrink-0 border border-zinc-800">
          <span class="w-3.5 h-3.5 rounded-full" :class="ledClass(fc.led_anim_type)" />
          <span class="text-[10px] text-zinc-300 font-mono font-bold mt-1.5">{{ fc.error_code }}</span>
        </div>
        <div class="flex-1 min-w-0">
          <div class="text-sm font-bold text-zinc-900">{{ store.tText(fc.symptom_title) }}</div>
          <div class="text-xs text-zinc-500 mt-0.5 leading-snug">{{ store.tText(fc.symptom_desc) }}</div>
        </div>
      </button>
    </div>

    <!-- Active Fault Precheck Checklist + Remediation Actions -->
    <div v-if="activeFault" class="rounded-2xl bg-white border border-stone-200 p-4 space-y-3.5 shadow-xs">
      <div class="flex items-center justify-between gap-2">
        <span class="text-[11px] font-mono font-bold text-zinc-500 uppercase tracking-wider">
          {{ t('fault.precheckTitle') }}
        </span>
        <span
          v-if="activeFault.prechecks.length"
          class="text-[10px] font-mono font-bold px-2 py-0.5 rounded tabular-nums"
          :class="allPrechecksDone ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-stone-100 text-zinc-600'"
        >
          {{ checkedCount }} / {{ activeFault.prechecks.length }}
        </span>
      </div>

      <div class="space-y-2">
        <label
          v-for="(pq, idx) in activeFault.prechecks"
          :key="idx"
          class="flex items-start gap-2.5 p-3 rounded-xl border text-xs font-medium cursor-pointer transition"
          :class="checkedPrechecks[idx] ? 'bg-emerald-50/40 border-emerald-300 text-zinc-900' : 'bg-stone-50 border-stone-200/80 text-zinc-800'"
        >
          <input v-model="checkedPrechecks[idx]" type="checkbox" class="mt-0.5 w-4 h-4 accent-zinc-900" />
          <span class="leading-snug">{{ store.tText(pq.q) }}</span>
        </label>
      </div>

      <div
        v-if="precheckNudge"
        class="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 font-medium"
      >
        {{ precheckNudge }}
      </div>

      <div v-if="voucherError" class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
        {{ voucherError }}
      </div>

      <div class="flex flex-col gap-2 pt-1">
        <button
          v-if="activeFault.fix_steps_ref.length"
          type="button"
          class="w-full h-12 rounded-xl bg-zinc-900 text-white font-semibold text-sm flex items-center justify-center gap-2"
          @click="jumpFixStep(activeFault.fix_steps_ref[0])"
        >
          <Wrench class="w-4 h-4 text-amber-400" />
          <span>{{ t('fault.jumpStep') }}</span>
        </button>

        <button
          type="button"
          class="w-full h-12 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 shadow-xs transition"
          :class="allPrechecksDone ? 'bg-blue-600 text-white' : 'bg-stone-100 text-zinc-700 border border-stone-300'"
          @click="handleClaimClick"
        >
          <Camera class="w-4 h-4" />
          <span>{{ t('fault.claimPart') }}</span>
        </button>
      </div>
    </div>

    <!-- Emergency Official Contact Card -->
    <div v-if="store.product.emergency_contact" class="p-3.5 rounded-2xl bg-white border border-stone-200 text-xs flex items-center justify-between gap-2">
      <div>
        <div class="font-semibold text-zinc-900">{{ store.product.emergency_contact.label }}</div>
        <div class="text-zinc-500 mt-0.5 font-mono">
          {{ store.product.emergency_contact.phone || store.product.emergency_contact.email }}
        </div>
      </div>
      <span class="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-stone-100 text-zinc-600">DIRECT SUPPORT</span>
    </div>

    <GuidedCameraModal
      v-model:show="showCamera"
      :step-id="activeFault?.fix_steps_ref[0] || '__UNBOXING__'"
      :spare-sku-hint="activeFault?.fallback_spare_sku || null"
      @result="onPhotoDone"
    />
  </div>
</template>

<script setup lang="ts">
import { Camera, Wrench } from 'lucide-vue-next'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { StepInspectResponse } from '../types/guide'
import { apiIssueVoucher } from '../utils/api'
import { trackEvent } from '../utils/telemetryQueue'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useGuideStore()

const selectedFaultId = ref('')
const checkedPrechecks = reactive<Record<number, boolean>>({})
const showCamera = ref(false)
const voucherError = ref('')
const precheckNudge = ref('')
const nudgeDismissedOnce = ref(false)

watch(
  () => [route.query.fault, store.activeBatch],
  () => {
    const cards = store.activeBatch?.content.fault_cards || []
    const qFault = route.query.fault as string | undefined
    if (qFault && cards.some((c) => c.fault_id === qFault)) {
      selectedFaultId.value = qFault
    } else if (cards.length && !selectedFaultId.value) {
      selectedFaultId.value = cards[0].fault_id
    }
  },
  { immediate: true },
)

const activeFault = computed(() => {
  return store.activeBatch?.content.fault_cards.find((c) => c.fault_id === selectedFaultId.value) || null
})

const checkedCount = computed(() => {
  const total = activeFault.value?.prechecks.length || 0
  let n = 0
  for (let i = 0; i < total; i++) {
    if (checkedPrechecks[i]) n++
  }
  return n
})

const allPrechecksDone = computed(() => {
  const total = activeFault.value?.prechecks.length || 0
  return total === 0 || checkedCount.value >= total
})

function handleClaimClick() {
  if (!allPrechecksDone.value && !nudgeDismissedOnce.value) {
    nudgeDismissedOnce.value = true
    precheckNudge.value =
      store.lang === 'zh'
        ? '建议先勾完上方开关/保护塞自检项（约 30% 无需寄件）；如已确认无误，再点一次下方按钮即可拍照申请补件。'
        : 'Please review the quick checks above first (fixes ~30% of issues). Tap again to continue with a photo.'
    return
  }
  precheckNudge.value = ''
  showCamera.value = true
}

function selectFault(id: string) {
  selectedFaultId.value = id
  precheckNudge.value = ''
  nudgeDismissedOnce.value = false
  Object.keys(checkedPrechecks).forEach((k) => delete checkedPrechecks[Number(k)])
}

function ledClass(animType: string) {
  if (animType === 'red_fast_blink_3') return 'led-red-fast-3'
  if (animType === 'red_green_alt') return 'led-red-green-alt'
  return 'led-red-solid'
}

function jumpFixStep(stepId: string) {
  if (!store.product || !store.activeBatch) return
  const step = store.activeBatch.content.steps.find((s) => s.step_id === stepId)
  const targetScene = step?.scene || 'unboxing_install'
  router.push(`/s/${store.product.short_code}/steps/${targetScene}?step=${encodeURIComponent(stepId)}`)
}

async function onPhotoDone(res: StepInspectResponse) {
  if (!store.product) return
  voucherError.value = ''
  try {
    const voucher = await apiIssueVoucher(
      store.product.session_token,
      () => store.refreshSessionToken(),
      {
        inspectLogId: res.inspect_log_id,
        matchedSpareSku: res.matched_spare_sku || activeFault.value?.fallback_spare_sku,
        lang: store.lang,
      },
    )
    store.setCurrentVoucher(voucher)
    trackEvent('fault_diagnosis', 'VOUCHER_ISSUE')
    router.push(`/s/${store.product.short_code}/voucher`)
  } catch {
    voucherError.value = store.lang === 'zh' ? '生成凭证失败，请重试。' : 'Failed to create voucher, please retry.'
  }
}
</script>
