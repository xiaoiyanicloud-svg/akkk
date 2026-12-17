<template>
  <div
    v-if="store.product && store.activeBatch"
    class="px-4 pt-4 space-y-3.5 flex-1 flex flex-col"
    :class="activeFault ? 'pb-[calc(140px+env(safe-area-inset-bottom))]' : 'pb-8'"
  >
    <!-- MODE A: All Faults List View (Matches LandingView Apple Support Grouped List) -->
    <template v-if="!activeFault">
      <!-- Standalone Pill Search Box on Canvas -->
      <div class="relative">
        <Search class="w-4 h-4 text-[#9CA3AF] absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          v-model="searchQuery"
          type="text"
          :placeholder="dynamicSearchPlaceholder"
          class="w-full h-10 pl-10 pr-8 rounded-full bg-white border border-black/[0.07] text-[13px] text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#111827]/40 transition"
        />
        <button
          v-if="searchQuery"
          type="button"
          aria-label="Clear search"
          class="absolute right-3 top-1/2 -translate-y-1/2 text-[#9CA3AF] hover:text-[#111827] text-sm font-bold leading-none cursor-pointer"
          @click="searchQuery = ''"
        >
          ×
        </button>
      </div>

      <!-- LED Blink Pattern Quick-Filter Capsules -->
      <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar py-0.5">
        <button
          v-for="pill in ledFilterOptions"
          :key="pill.key"
          type="button"
          class="shrink-0 h-8 px-3 rounded-full border text-[11.5px] font-semibold inline-flex items-center gap-1.5 transition cursor-pointer"
          :class="
            selectedLedFilter === pill.key
              ? 'bg-[#111827] text-white border-[#111827]'
              : 'bg-white text-[#374151] border-black/[0.08] hover:border-black/20'
          "
          @click="selectedLedFilter = pill.key"
        >
          <span
            v-if="pill.dotClass"
            class="w-2 h-2 rounded-full shrink-0"
            :class="pill.dotClass"
          />
          <span>{{ pill.label }}</span>
        </button>
      </div>

      <!-- Clean Inset Grouped Fault List (LED Dot + Light Monospace Error Code) -->
      <div
        v-if="visibleFaults.length"
        class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]"
      >
        <button
          v-for="fc in visibleFaults"
          :key="fc.fault_id"
          type="button"
          class="w-full px-3.5 py-3 text-left flex items-center gap-3 active:bg-[#F5F6F8] transition cursor-pointer"
          @click="openFaultDetail(fc.fault_id)"
        >
          <div class="w-[56px] shrink-0 flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full shrink-0" :class="ledClass(fc.led_anim_type)" />
            <span class="text-[11.5px] font-mono font-semibold text-[#374151] tracking-tight truncate">
              {{ fc.error_code }}
            </span>
          </div>
          <div class="flex-1 min-w-0">
            <div class="text-[13.5px] font-semibold text-[#111827] leading-snug line-clamp-2">
              {{ store.tText(fc.symptom_title) }}
            </div>
            <div class="text-[11.5px] text-[#6B7280] truncate mt-0.5">
              {{ store.tText(fc.symptom_desc) }}
            </div>
          </div>
          <ChevronRight class="w-4 h-4 text-[#C4C9D2] shrink-0" />
        </button>
      </div>

      <!-- Unmatched Search / Filter State -->
      <div
        v-else-if="searchQuery.trim() || selectedLedFilter !== 'all'"
        class="ak-grouped-list p-4 text-center space-y-2.5"
      >
        <div class="text-xs text-[#6B7280]">
          {{
            store.lang === 'zh'
              ? '未匹配到该灯效或报错码，可重置筛选或拍照申请免费补件'
              : store.lang === 'de'
                ? 'Kein passender Fehlercode — Filter zurücksetzen oder Foto für Gratis-Ersatz senden'
                : 'No matching LED or code — reset filter or snap a photo for a free part'
          }}
        </div>
        <div class="flex items-center justify-center gap-2">
          <button
            v-if="selectedLedFilter !== 'all' || searchQuery.trim()"
            type="button"
            class="px-3.5 py-2 rounded-[10px] border border-black/[0.08] bg-[#F5F6F8] text-[#111827] text-xs font-semibold cursor-pointer"
            @click="resetFaultFilters"
          >
            {{ store.lang === 'zh' ? '显示全部异常' : store.lang === 'de' ? 'Alle anzeigen' : 'Show All' }}
          </button>
          <button
            type="button"
            class="px-4 py-2 rounded-[10px] bg-[#111827] text-white text-xs font-semibold cursor-pointer"
            @click="openGeneralEvidenceCamera"
          >
            {{ store.lang === 'zh' ? '拍照申请免费补件' : store.lang === 'de' ? 'Gratis-Ersatz per Foto' : 'Request Free Part' }}
          </button>
        </div>
      </div>

      <!-- Quiet Secondary Row for Unlisted Symptom / Missing Part -->
      <section class="ak-grouped-list px-3.5 py-3 flex items-center justify-between gap-3">
        <div class="min-w-0">
          <div class="text-[13px] font-semibold text-[#111827]">
            {{ store.lang === 'zh' ? '未找到对应症状 / 开箱少小件' : store.lang === 'de' ? 'Sonstiges Problem / Fehlteil' : 'Unlisted Issue / Missing Part' }}
          </div>
          <div class="text-[11px] text-[#6B7280] mt-0.5 truncate">
            {{ store.lang === 'zh' ? '拍照上传现场情况，生成 4 位免费补件口令' : store.lang === 'de' ? 'Foto hochladen für 4-stelligen Code' : 'Upload a photo for a 4-char support code' }}
          </div>
        </div>
        <button
          type="button"
          class="shrink-0 h-8.5 px-3 rounded-full bg-[#F5F6F8] hover:bg-black/[0.06] text-[#111827] text-xs font-semibold inline-flex items-center gap-1.5 transition cursor-pointer"
          @click="openGeneralEvidenceCamera"
        >
          <Camera class="w-3.5 h-3.5 text-[#2563EB]" />
          <span>{{ store.lang === 'zh' ? '去申请' : store.lang === 'de' ? 'Beantragen' : 'Apply' }}</span>
        </button>
      </section>
    </template>

    <!-- MODE B: Fault Detail View -->
    <template v-else>
      <!-- 1. Clean Fault Summary Header -->
      <section class="ak-grouped-list p-4 space-y-2">
        <div class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[6px] bg-[#F3F4F6]">
          <span class="w-2 h-2 rounded-full shrink-0" :class="ledClass(activeFault.led_anim_type)" />
          <span class="text-[11px] font-mono font-semibold text-[#374151] leading-none">
            {{ activeFault.error_code }}
          </span>
          <span class="text-[10.5px] text-[#6B7280] leading-none">
            · {{ ledPatternLabel(activeFault.led_anim_type) }}
          </span>
        </div>
        <h2 class="text-[16px] font-bold tracking-[-0.015em] text-[#111827] leading-snug m-0">
          {{ store.tText(activeFault.symptom_title) }}
        </h2>
        <p class="text-[12.5px] text-[#6B7280] leading-relaxed m-0">
          {{ store.tText(activeFault.symptom_desc) }}
        </p>
      </section>

      <!-- 2. Clean Numbered Troubleshooting Steps List (All prechecks + ALL fix_steps_ref) -->
      <section class="ak-grouped-list p-4 space-y-4">
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-semibold text-[#6B7280]">
            {{ store.lang === 'zh' ? '排查步骤' : store.lang === 'de' ? 'Prüfschritte' : 'Troubleshooting Steps' }}
          </span>
          <span
            v-if="totalPrechecks > 0"
            class="text-[11px] font-mono font-semibold tabular-nums"
            :class="allPrechecksDone ? 'text-[#2563EB]' : 'text-[#6B7280]'"
          >
            {{
              store.lang === 'zh'
                ? `已核对 ${checkedPrecheckCount}/${totalPrechecks}`
                : `${checkedPrecheckCount}/${totalPrechecks}`
            }}
          </span>
        </div>

        <ol class="space-y-3.5 m-0 p-0 list-none">
          <li
            v-for="(pq, idx) in activeFault.prechecks"
            :key="`pq_${idx}`"
            class="flex items-start gap-3 cursor-pointer select-none"
            @click="checkedPrechecks[idx] = !checkedPrechecks[idx]"
          >
            <span
              class="mt-0.5 w-6 h-6 rounded-full border flex items-center justify-center font-mono text-xs font-bold shrink-0 tabular-nums transition"
              :class="
                checkedPrechecks[idx]
                  ? 'bg-[#111827] border-[#111827] text-white'
                  : 'bg-[#F5F6F8] border-black/[0.08] text-[#111827]'
              "
            >
              <Check v-if="checkedPrechecks[idx]" class="w-3.5 h-3.5 stroke-[2.5]" />
              <span v-else>{{ idx + 1 }}</span>
            </span>
            <div
              class="flex-1 min-w-0 text-[14px] leading-relaxed transition"
              :class="checkedPrechecks[idx] ? 'text-[#6B7280]' : 'text-[#111827]'"
            >
              {{ store.tText(pq.q) }}
            </div>
          </li>

          <!-- Precheck All-Done Interactive Feedback Banner -->
          <li
            v-if="allPrechecksDone"
            class="px-3 py-2.5 rounded-[10px] bg-blue-50/70 border border-blue-200/80 text-xs text-[#1E3A8A] font-medium flex items-start gap-2"
          >
            <CheckCircle2 class="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" />
            <span>{{ precheckDoneSummary }}</span>
          </li>

          <!-- Render ALL linked repair steps from fix_steps_ref -->
          <li
            v-for="(step, sIdx) in linkedFixSteps"
            :key="step.step_id"
            class="flex items-start gap-3 pt-3 border-t border-[#F1F3F5]"
          >
            <span class="mt-0.5 w-6 h-6 rounded-full bg-[#F5F6F8] border border-black/[0.08] text-[#111827] flex items-center justify-center font-mono text-xs font-bold shrink-0 tabular-nums">
              {{ totalPrechecks + sIdx + 1 }}
            </span>
            <div class="flex-1 min-w-0 space-y-1.5">
              <div class="text-[14px] font-semibold text-[#111827] leading-relaxed">
                {{ linkedStepTitle(step) }}
              </div>
              <p class="text-xs text-[#6B7280] leading-relaxed m-0">
                {{ store.tText(step.instruction) }}
              </p>
              <button
                type="button"
                class="inline-flex items-center gap-0.5 text-xs font-semibold text-[#2563EB] hover:text-blue-700 cursor-pointer"
                @click="jumpFixStep(step.step_id)"
              >
                <span>
                  {{ store.lang === 'zh' ? '查看图解步骤' : store.lang === 'de' ? 'Schritt-Anleitung öffnen' : 'Open Visual Step' }}
                </span>
                <ChevronRight class="w-3.5 h-3.5" />
              </button>
            </div>
          </li>
        </ol>
      </section>

      <div
        v-if="voucherError"
        class="px-3.5 py-2.5 rounded-[12px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C] font-medium"
      >
        {{ voucherError }}
      </div>

      <!-- 3. Fixed Bottom Stop-Loss Decision Bar (Wet-Hand >= 56px + Safe-Area) -->
      <div class="fixed bottom-0 inset-x-0 z-20 flex justify-center pointer-events-none">
        <div class="w-full max-w-[430px] bg-white/92 backdrop-blur-md border-t border-black/[0.06] px-4 pt-2.5 pb-[calc(10px+env(safe-area-inset-bottom))] space-y-2 pointer-events-auto">
          <button
            type="button"
            class="w-full h-12 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-sm active:scale-[0.99] transition cursor-pointer"
            @click="markSelfResolved"
          >
            {{
              store.lang === 'zh'
                ? '已解决，机器正常'
                : store.lang === 'de'
                  ? 'Gelöst · Gerät läuft normal'
                  : 'Resolved · Unit Works Normally'
            }}
          </button>

          <button
            type="button"
            class="w-full h-11 rounded-[12px] border border-black/[0.08] bg-white hover:bg-[#F5F6F8] text-[#111827] font-semibold text-xs transition cursor-pointer"
            @click="openFaultSpareModal"
          >
            {{
              store.lang === 'zh'
                ? '仍未解决 / 申请免费补件'
                : store.lang === 'de'
                  ? 'Noch ungelöst · Gratis-Ersatz'
                  : 'Still Unresolved · Request Free Part'
            }}
          </button>
        </div>
      </div>
    </template>

    <GuidedCameraModal
      v-model:show="showCamera"
      step-id="__UNBOXING__"
      :spare-sku-hint="cameraSpareSku"
      :is-unboxing="true"
      :fault-context="activeFaultContext"
      :fault-id="activeFault?.fault_id || null"
      @claimed="onClaimCreated"
    />
  </div>
</template>

<script setup lang="ts">
import { Camera, Check, CheckCircle2, ChevronRight, Search } from 'lucide-vue-next'
import { showToast } from 'vant'
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { GuideStep, H5ClaimTicket } from '../types/guide'
import { trackH5Event } from '../utils/telemetryQueue'

type LedFilterKey = 'all' | 'red_solid' | 'red_fast_blink_3' | 'red_green_alt'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useGuideStore()

const searchQuery = ref('')
const selectedLedFilter = ref<LedFilterKey>('all')
const checkedPrechecks = reactive<Record<number, boolean>>({})
const showCamera = ref(false)
const cameraSpareSku = ref<string | null>(null)
const voucherError = ref('')

const ledFilterOptions = computed<{ key: LedFilterKey; label: string; dotClass: string }[]>(() => {
  const l = store.lang
  return [
    { key: 'all', label: l === 'zh' ? '全部' : l === 'de' ? 'Alle' : 'All', dotClass: '' },
    {
      key: 'red_solid',
      label: l === 'zh' ? '红灯常亮' : l === 'de' ? 'Rot Dauer' : 'Solid Red',
      dotClass: 'led-red-solid',
    },
    {
      key: 'red_fast_blink_3',
      label: l === 'zh' ? '红灯快闪' : l === 'de' ? 'Rot Blinken' : 'Fast Blink',
      dotClass: 'led-red-fast-3',
    },
    {
      key: 'red_green_alt',
      label: l === 'zh' ? '红绿交替' : l === 'de' ? 'Rot-Grün' : 'Red-Green',
      dotClass: 'led-red-green-alt',
    },
  ]
})

const activeFault = computed(() => {
  const qFault = route.query.fault as string | undefined
  if (!qFault) return null
  return store.activeBatch?.content.fault_cards.find((c) => c.fault_id === qFault) || null
})

watch(
  () => route.query.fault,
  () => {
    voucherError.value = ''
    Object.keys(checkedPrechecks).forEach((k) => delete checkedPrechecks[Number(k)])
  },
)

const dynamicSearchPlaceholder = computed(() => {
  const codes = (store.activeBatch?.content.fault_cards || [])
    .map((fc) => fc.error_code)
    .filter(Boolean)
    .slice(0, 2)
  if (!codes.length) return t('landing.searchPlaceholderGeneric')
  return t('landing.searchPlaceholderWithCodes', { codes: codes.join(' / ') })
})

const visibleFaults = computed(() => {
  const all = store.activeBatch?.content.fault_cards || []
  const led = selectedLedFilter.value
  const q = searchQuery.value.trim().toLowerCase()
  return all.filter((fc) => {
    if (led !== 'all' && fc.led_anim_type !== led) return false
    if (!q) return true
    const title = store.tText(fc.symptom_title).toLowerCase()
    const desc = store.tText(fc.symptom_desc).toLowerCase()
    return fc.error_code.toLowerCase().includes(q) || title.includes(q) || desc.includes(q)
  })
})

const linkedFixSteps = computed<GuideStep[]>(() => {
  const refs = activeFault.value?.fix_steps_ref || []
  const allSteps = store.activeBatch?.content.steps || []
  const seen = new Set<string>()
  const out: GuideStep[] = []
  for (const sid of refs) {
    if (!sid || seen.has(sid)) continue
    const found = allSteps.find((s) => s.step_id === sid)
    if (found) {
      seen.add(sid)
      out.push(found)
    }
  }
  return out
})

const totalPrechecks = computed(() => activeFault.value?.prechecks.length || 0)
const checkedPrecheckCount = computed(() => {
  const total = totalPrechecks.value
  let count = 0
  for (let i = 0; i < total; i++) {
    if (checkedPrechecks[i]) count++
  }
  return count
})
const allPrechecksDone = computed(
  () => totalPrechecks.value > 0 && checkedPrecheckCount.value === totalPrechecks.value,
)

const precheckDoneSummary = computed(() => {
  const n = totalPrechecks.value
  if (store.lang === 'zh') {
    return linkedFixSteps.value.length
      ? `已完成 ${n}/${n} 项基础核对，请按下方图解处理或直接申请免费补件`
      : `已完成 ${n}/${n} 项基础核对，如仍未恢复请点下方「仍未解决 / 申请免费补件」`
  }
  if (store.lang === 'de') {
    return linkedFixSteps.value.length
      ? `${n}/${n} Prüfpunkte bestätigt — bitte Anleitung unten folgen oder Gratis-Ersatz anfordern`
      : `${n}/${n} Prüfpunkte bestätigt — falls ungelöst, unten Gratis-Ersatz anfordern`
  }
  return linkedFixSteps.value.length
    ? `Completed ${n}/${n} checks — follow visual steps below or request a free spare part`
    : `Completed ${n}/${n} checks — tap below to request a free part if unresolved`
})

const activeFaultContext = computed(() => {
  if (!activeFault.value) return null
  return `${activeFault.value.error_code} · ${store.tText(activeFault.value.symptom_title)}`
})

function resetFaultFilters() {
  searchQuery.value = ''
  selectedLedFilter.value = 'all'
}

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function linkedStepTitle(step: GuideStep): string {
  return store
    .tText(step.title)
    .replace(/^(第\s*\d+\s*步[：:\s]*|Step\s*\d+[：:\s]*|Schritt\s*\d+[：:\s]*)/i, '')
}

function ledPatternLabel(animType: string): string {
  const l = store.lang
  if (animType === 'red_fast_blink_3') {
    return l === 'zh' ? '红灯快闪' : l === 'de' ? 'Rot Blinken' : 'Fast Blink'
  }
  if (animType === 'red_green_alt') {
    return l === 'zh' ? '红绿交替' : l === 'de' ? 'Rot-Grün' : 'Red-Green'
  }
  return l === 'zh' ? '红灯常亮' : l === 'de' ? 'Rot Dauerlicht' : 'Solid Red'
}

function openFaultDetail(faultId: string) {
  router.push({
    path: route.path,
    query: contextQuery({ fault: faultId }),
  })
}

function resolveEligibleSpareSku(sku?: string | null): string | null {
  if (!sku) return null
  const matched = store.product?.spares.find((s) => s.sku === sku)
  return matched && matched.allow_free_claim !== false ? sku : null
}

function openFaultSpareModal() {
  if (!activeFault.value) return
  cameraSpareSku.value = resolveEligibleSpareSku(activeFault.value.fallback_spare_sku)
  showCamera.value = true
}

function openGeneralEvidenceCamera() {
  cameraSpareSku.value = resolveEligibleSpareSku(activeFault.value?.fallback_spare_sku)
  showCamera.value = true
}

function markSelfResolved() {
  trackH5Event(store.product?.product_id, 'FAULT_SOLVED', activeFault.value?.fault_id)
  showToast({
    message:
      store.lang === 'zh'
        ? '已记录设备恢复正常'
        : store.lang === 'de'
          ? 'Als gelöst markiert'
          : 'Marked as resolved',
    duration: 2200,
  })
  if (
    typeof window !== 'undefined' &&
    typeof window.history.state?.back === 'string' &&
    window.history.state.back.startsWith('/s/')
  ) {
    router.back()
    return
  }
  router.push({
    path: `/s/${store.product?.short_code || 'ro600'}`,
    query: contextQuery(),
  })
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

function onClaimCreated(claim: H5ClaimTicket) {
  if (!store.product) return
  voucherError.value = ''
  store.setCurrentClaim(claim)
  router.push({
    path: `/s/${store.product.short_code}/voucher`,
    query: contextQuery({ code: claim.code }),
  })
}
</script>
