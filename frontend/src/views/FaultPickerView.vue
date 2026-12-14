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
      <div class="text-[11px] font-mono font-bold text-zinc-500 uppercase tracking-wider">
        {{ t('fault.precheckTitle') }}
      </div>

      <div class="space-y-2">
        <label
          v-for="(pq, idx) in activeFault.prechecks"
          :key="idx"
          class="flex items-start gap-2.5 p-3 rounded-xl bg-stone-50 border border-stone-200/80 text-xs text-zinc-800 font-medium cursor-pointer"
        >
          <input v-model="checkedPrechecks[idx]" type="checkbox" class="mt-0.5 w-4 h-4 accent-zinc-900" />
          <span class="leading-snug">{{ store.tText(pq.q) }}</span>
        </label>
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
          class="w-full h-12 rounded-xl bg-blue-600 text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-xs"
          @click="showCamera = true"
        >
          <Camera class="w-4 h-4" />
          <span>{{ t('fault.claimPart') }}</span>
        </button>
      </div>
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

function selectFault(id: string) {
  selectedFaultId.value = id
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
    store.currentVoucher = voucher
    trackEvent('fault_diagnosis', 'VOUCHER_ISSUE')
    router.push(`/s/${store.product.short_code}/voucher`)
  } catch {
    voucherError.value = store.lang === 'zh' ? '生成凭证失败，请重试。' : 'Failed to create voucher, please retry.'
  }
}
</script>
