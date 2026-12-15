<template>
  <div v-if="store.product && store.activeBatch" class="p-3.5 space-y-3.5 pb-16">
    <!-- Header Guidance -->
    <div class="px-0.5 space-y-1">
      <h2 class="text-base font-extrabold text-slate-900 tracking-tight">{{ t('fault.title') }}</h2>
      <p class="text-xs text-slate-500 leading-relaxed">{{ t('fault.subtitle') }}</p>
    </div>

    <!-- Inline Accordion Hardware Symptom Matrix (Zero Scroll Disconnect) -->
    <div class="space-y-2.5">
      <section
        v-for="fc in store.activeBatch.content.fault_cards"
        :key="fc.fault_id"
        class="ak-card rounded-2xl overflow-hidden transition"
        :class="selectedFaultId === fc.fault_id ? 'ring-1.5 ring-slate-900 border-slate-900 shadow-md' : ''"
      >
        <!-- Fault Header Row -->
        <button
          type="button"
          class="w-full p-3.5 text-left flex items-center gap-3 transition"
          :class="selectedFaultId === fc.fault_id ? 'bg-slate-50/90' : 'bg-white hover:bg-slate-50/50'"
          @click="toggleFault(fc.fault_id)"
        >
          <!-- Realistic Control Panel LED Bezel -->
          <div class="w-15 h-13 rounded-xl bg-slate-900 flex flex-col items-center justify-center shrink-0 border border-slate-800 shadow-inner">
            <span class="w-3 h-3 rounded-full" :class="ledClass(fc.led_anim_type)" />
            <span class="text-[10px] text-slate-200 font-mono font-bold mt-1.5 leading-none">{{ fc.error_code }}</span>
          </div>

          <div class="flex-1 min-w-0">
            <div class="text-[13px] sm:text-sm font-bold text-slate-900 leading-snug">
              {{ store.tText(fc.symptom_title) }}
            </div>
            <div class="text-xs text-slate-500 mt-0.5 leading-snug">
              {{ store.tText(fc.symptom_desc) }}
            </div>
          </div>

          <span
            class="w-6 h-6 rounded-lg flex items-center justify-center shrink-0 transition"
            :class="selectedFaultId === fc.fault_id ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-500'"
          >
            <ChevronDown
              class="w-3.5 h-3.5 transition-transform duration-200"
              :class="selectedFaultId === fc.fault_id ? 'rotate-180' : ''"
            />
          </span>
        </button>

        <!-- Inline Expanded Diagnostic & Resolution Panel -->
        <div
          v-if="selectedFaultId === fc.fault_id"
          class="px-3.5 pb-4 pt-3 border-t border-slate-200/80 bg-white space-y-3.5"
        >
          <!-- Step 1: 30-Second Sanity Prechecks -->
          <div v-if="fc.prechecks.length" class="space-y-2">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-bold text-slate-700">
                {{ t('fault.precheckTitle') }}
              </span>
              <span
                class="text-[10px] font-mono font-bold px-2 py-0.5 rounded tabular-nums"
                :class="
                  allPrechecksDone
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    : 'bg-slate-100 text-slate-600'
                "
              >
                {{ checkedCount }} / {{ fc.prechecks.length }}
              </span>
            </div>

            <div class="space-y-1.5">
              <button
                v-for="(pq, idx) in fc.prechecks"
                :key="idx"
                type="button"
                class="w-full flex items-start gap-2.5 p-2.5 rounded-xl border text-left text-xs font-medium transition"
                :class="
                  checkedPrechecks[idx]
                    ? 'bg-emerald-50/60 border-emerald-400 text-slate-900'
                    : 'bg-slate-50/80 border-slate-200 text-slate-800 hover:bg-slate-100/70'
                "
                @click="checkedPrechecks[idx] = !checkedPrechecks[idx]"
              >
                <span
                  class="mt-0.5 w-4.5 h-4.5 rounded-md flex items-center justify-center border shrink-0 transition"
                  :class="
                    checkedPrechecks[idx]
                      ? 'bg-emerald-600 border-emerald-600 text-white'
                      : 'bg-white border-slate-300'
                  "
                >
                  <Check v-if="checkedPrechecks[idx]" class="w-3 h-3 stroke-[3]" />
                </span>
                <span class="leading-relaxed">{{ store.tText(pq.q) }}</span>
              </button>
            </div>
          </div>

          <div
            v-if="precheckNudge"
            class="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 font-medium leading-relaxed"
          >
            {{ precheckNudge }}
          </div>

          <div v-if="voucherError" class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
            {{ voucherError }}
          </div>

          <!-- Step 2: Dual Resolution CTAs -->
          <div class="space-y-2 pt-0.5">
            <div class="text-[11px] font-bold text-slate-700">{{ t('fault.remedyTitle') }}</div>

            <!-- Path A: Guided 1-Min Self-Fix Step -->
            <button
              v-if="fc.fix_steps_ref.length"
              type="button"
              class="w-full py-3 px-3.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-left flex items-center justify-between gap-2 shadow-xs active:scale-[0.99] transition"
              @click="jumpFixStep(fc.fix_steps_ref[0])"
            >
              <div class="flex items-center gap-2.5 min-w-0">
                <Wrench class="w-4 h-4 text-amber-400 shrink-0" />
                <div class="min-w-0">
                  <div class="text-xs font-bold">{{ t('fault.jumpStep') }}</div>
                  <div v-if="linkedStepTitle(fc.fix_steps_ref[0])" class="text-[11px] text-slate-300 truncate mt-0.5">
                    {{ linkedStepTitle(fc.fix_steps_ref[0]) }}
                  </div>
                </div>
              </div>
              <ArrowRight class="w-4 h-4 text-amber-400 shrink-0" />
            </button>

            <!-- Path B: Free Spare Part Dispatch (Anti-Return Anchor) -->
            <button
              type="button"
              class="w-full py-3 px-3.5 rounded-xl text-left flex items-center justify-between gap-2 transition border"
              :class="
                allPrechecksDone
                  ? 'bg-blue-600 hover:bg-blue-700 text-white border-blue-600 shadow-xs'
                  : 'bg-blue-50/70 hover:bg-blue-50 text-blue-950 border-blue-200'
              "
              @click="handleClaimClick(fc.fallback_spare_sku)"
            >
              <div class="flex items-center gap-2.5 min-w-0">
                <Camera class="w-4 h-4 shrink-0" :class="allPrechecksDone ? 'text-white' : 'text-blue-600'" />
                <div class="min-w-0">
                  <div class="text-xs font-bold">{{ t('fault.claimPart') }}</div>
                  <div
                    v-if="matchedSpareLabel(fc.fallback_spare_sku)"
                    class="text-[11px] truncate mt-0.5"
                    :class="allPrechecksDone ? 'text-blue-100' : 'text-blue-700'"
                  >
                    {{
                      store.lang === 'zh'
                        ? `关联免费补寄配件：${matchedSpareLabel(fc.fallback_spare_sku)}`
                        : `Matched Free Spare: ${matchedSpareLabel(fc.fallback_spare_sku)}`
                    }}
                  </div>
                </div>
              </div>
              <ArrowRight class="w-4 h-4 shrink-0" :class="allPrechecksDone ? 'text-white' : 'text-blue-600'" />
            </button>
          </div>
        </div>
      </section>
    </div>

    <!-- Unlisted Issue / Missing or Damaged Box Part Direct Evidence Card -->
    <section class="ak-card rounded-2xl p-3.5 space-y-2.5 border-amber-200/90">
      <div class="flex items-start gap-2.5">
        <div class="w-9 h-9 rounded-xl bg-amber-50 border border-amber-200 flex items-center justify-center shrink-0">
          <PackageCheck class="w-4 h-4 text-amber-700" />
        </div>
        <div class="min-w-0">
          <h3 class="text-xs font-bold text-slate-900">{{ t('fault.otherIssueTitle') }}</h3>
          <p class="text-[11px] text-slate-500 mt-0.5 leading-snug">{{ t('fault.otherIssueSub') }}</p>
        </div>
      </div>
      <button
        type="button"
        class="w-full h-10 rounded-xl bg-amber-500 hover:bg-amber-600 text-slate-950 font-bold text-xs flex items-center justify-center gap-1.5 transition"
        @click="openGeneralEvidenceCamera"
      >
        <Camera class="w-3.5 h-3.5" />
        <span>{{ t('fault.otherIssueBtn') }}</span>
      </button>
    </section>

    <!-- Official Technical Contact Reassurance Card (Zero Outbound Web URLs) -->
    <div
      v-if="store.product.emergency_contact"
      class="ak-card p-3.5 rounded-2xl text-xs flex items-center justify-between gap-2"
    >
      <div class="flex items-center gap-2.5 min-w-0">
        <div class="w-8 h-8 rounded-xl bg-slate-100 flex items-center justify-center shrink-0">
          <PhoneCall class="w-4 h-4 text-slate-700" />
        </div>
        <div class="min-w-0">
          <div class="font-bold text-slate-900 truncate">{{ store.product.emergency_contact.label }}</div>
          <div class="text-slate-500 mt-0.5 font-mono select-all truncate">
            {{ store.product.emergency_contact.phone || store.product.emergency_contact.email }}
          </div>
        </div>
      </div>
      <span class="text-[10px] font-mono font-semibold uppercase px-2 py-1 rounded-lg bg-slate-100 text-slate-600 shrink-0">
        {{ store.lang === 'zh' ? '官方专线' : 'OFFICIAL' }}
      </span>
    </div>

    <GuidedCameraModal
      v-model:show="showCamera"
      :step-id="cameraStepId"
      :spare-sku-hint="cameraSpareSku"
      :is-unboxing="cameraIsGeneral"
      @result="onPhotoDone"
    />
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, Camera, Check, ChevronDown, PackageCheck, PhoneCall, Wrench } from 'lucide-vue-next'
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
const cameraSpareSku = ref<string | null>(null)
const cameraIsGeneral = ref(false)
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

const cameraStepId = computed(() => {
  if (cameraIsGeneral.value) return '__UNBOXING__'
  return activeFault.value?.fix_steps_ref[0] || '__UNBOXING__'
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

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function linkedStepTitle(stepId: string): string {
  const st = store.activeBatch?.content.steps.find((s) => s.step_id === stepId)
  return st ? store.tText(st.title) : ''
}

function matchedSpareLabel(sku: string | null): string {
  if (!sku || !store.product) return ''
  const sp = store.product.spares.find((s) => s.sku === sku)
  return sp ? store.tText(sp.name_i18n) : sku
}

function toggleFault(id: string) {
  if (selectedFaultId.value === id) {
    selectedFaultId.value = ''
    return
  }
  selectedFaultId.value = id
  precheckNudge.value = ''
  nudgeDismissedOnce.value = false
  Object.keys(checkedPrechecks).forEach((k) => delete checkedPrechecks[Number(k)])
}

function handleClaimClick(fallbackSku: string | null) {
  if (!allPrechecksDone.value && !nudgeDismissedOnce.value) {
    nudgeDismissedOnce.value = true
    precheckNudge.value =
      store.lang === 'zh'
        ? '提示：先核对上方自检项可当场解决约 30% 假故障；如您已在机器旁确认无误，再点一次下方蓝钮即可直接拍照申领补件。'
        : store.lang === 'de'
          ? 'Tipp: Bitte prüfen Sie kurz die Punkte oben (~30% sofort gelöst). Erneut tippen, um direkt ein Foto für Ersatzteile aufzunehmen.'
          : 'Tip: Quick checks above resolve ~30% of alarms instantly. Tap the button again to snap a photo for your replacement part code.'
    return
  }
  precheckNudge.value = ''
  cameraIsGeneral.value = false
  cameraSpareSku.value = fallbackSku
  showCamera.value = true
}

function openGeneralEvidenceCamera() {
  cameraIsGeneral.value = true
  cameraSpareSku.value = activeFault.value?.fallback_spare_sku || null
  showCamera.value = true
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
  router.push({
    path: `/s/${store.product.short_code}/steps/${targetScene}`,
    query: contextQuery({ step: stepId }),
  })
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
        matchedSpareSku: res.matched_spare_sku || cameraSpareSku.value,
        lang: store.lang,
      },
    )
    store.setCurrentVoucher(voucher)
    trackEvent('fault_diagnosis', 'VOUCHER_ISSUE')
    router.push({
      path: `/s/${store.product.short_code}/voucher`,
      query: contextQuery(),
    })
  } catch {
    voucherError.value = store.lang === 'zh' ? '生成凭证失败，请重试。' : 'Failed to create voucher, please retry.'
  }
}
</script>
