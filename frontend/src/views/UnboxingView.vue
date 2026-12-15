<template>
  <div v-if="store.product && store.activeBatch" class="p-3.5 space-y-3.5 pb-28">
    <!-- Highlight Banner when Entering via "Missing / Damaged Part" Quick Rescue -->
    <div
      v-if="isClaimFocus"
      class="rounded-2xl bg-amber-50 border border-amber-300 p-3.5 flex items-start gap-2.5 shadow-xs"
    >
      <PackageCheck class="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
      <div class="text-xs text-amber-950 leading-relaxed">
        <span class="font-bold">
          {{
            store.lang === 'zh'
              ? '少件/破损免退整机直补通道：'
              : store.lang === 'de'
                ? 'Direkter Ersatzteil-Service: '
                : 'Free Spare Dispatch (No Full Return): '
          }}
        </span>
        <span>
          {{
            store.lang === 'zh'
              ? '直接点击下方对应小件上的【缺损免费补寄】，拍一张开箱照即刻生成 4 位补发口令。'
              : store.lang === 'de'
                ? 'Tippen Sie beim fehlenden Teil auf „Gratis-Ersatz“ und machen Sie ein Foto für Ihren 4-stelligen Code.'
                : 'Tap "Missing? Free Spare" on the affected part below and snap 1 photo to get your 4-char support code.'
          }}
        </span>
      </div>
    </div>

    <!-- 1. Environment / Spec Variant Selector (Top Priority Personalization) -->
    <section
      v-if="store.activeBatch.content.spec_options.length"
      class="ak-card rounded-2xl p-3.5 space-y-2.5"
    >
      <div class="flex items-center gap-1.5">
        <Sliders class="w-3.5 h-3.5 text-blue-600 shrink-0" />
        <h2 class="text-xs font-bold text-slate-900">{{ t('unboxing.specTitle') }}</h2>
      </div>

      <div class="space-y-2">
        <button
          v-for="sp in store.activeBatch.content.spec_options"
          :key="sp.key"
          type="button"
          class="w-full px-3.5 py-2.5 rounded-xl border text-left text-xs sm:text-[13px] font-semibold flex items-center justify-between gap-2 transition"
          :class="
            store.selectedSpec === sp.key
              ? 'border-slate-900 bg-slate-900 text-white shadow-xs'
              : 'border-slate-200 bg-slate-50/70 text-slate-700 hover:bg-white hover:border-slate-300'
          "
          @click="store.selectedSpec = sp.key"
        >
          <span>{{ store.tText(sp.label) }}</span>
          <span
            class="w-5 h-5 rounded-full flex items-center justify-center border shrink-0"
            :class="
              store.selectedSpec === sp.key
                ? 'bg-amber-400 border-amber-400 text-slate-950'
                : 'border-slate-300 bg-white'
            "
          >
            <Check v-if="store.selectedSpec === sp.key" class="w-3 h-3 stroke-[3]" />
          </span>
        </button>
      </div>
    </section>

    <!-- 2. Visual Box Parts Checklist & 1-Tap Spare Dispatch -->
    <section class="ak-card rounded-2xl p-3.5 space-y-3">
      <div class="flex items-center justify-between gap-2">
        <h2 class="text-xs font-bold text-slate-900">{{ t('unboxing.partsTitle') }}</h2>
        <button
          type="button"
          class="text-[11px] font-semibold px-2.5 py-1 rounded-lg border transition flex items-center gap-1"
          :class="
            allItemsChecked
              ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
              : 'bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100'
          "
          @click="toggleAllItems"
        >
          <Check class="w-3 h-3 stroke-[2.5]" />
          <span>{{ allItemsChecked ? t('unboxing.allCheckedDone') : t('unboxing.checkAllBtn') }}</span>
        </button>
      </div>

      <p class="text-[11px] text-slate-500 leading-relaxed">
        {{ t('unboxing.tip') }}
      </p>

      <div class="grid grid-cols-2 gap-2.5">
        <div
          v-for="item in parsedItems"
          :key="item.raw.id"
          class="rounded-xl border p-2.5 flex flex-col justify-between gap-2 transition cursor-pointer"
          :class="
            isChecked(item.raw.id)
              ? 'border-emerald-500 bg-emerald-50/25 ring-1 ring-emerald-500/20'
              : 'border-slate-200/90 bg-white hover:border-slate-300'
          "
          @click="toggleItem(item.raw.id)"
        >
          <div class="space-y-2">
            <div class="relative rounded-lg overflow-hidden border border-slate-200/80 h-22">
              <HardwarePartVisual
                mode="part"
                :short-code="store.product.short_code"
                :img-url="item.raw.thumb_url"
                :alt="item.cleanName"
                class="w-full h-full"
              />
              <!-- Quantity Pill Bottom-Left -->
              <span
                v-if="item.qtyBadge"
                class="absolute bottom-1.5 left-1.5 px-1.5 py-0.5 rounded bg-slate-900/85 text-white font-mono text-[10px] font-bold"
              >
                {{ item.qtyBadge }}
              </span>
              <!-- Checkmark Pill Top-Right -->
              <span
                class="absolute top-1.5 right-1.5 w-5.5 h-5.5 rounded-full flex items-center justify-center transition shadow-xs"
                :class="
                  isChecked(item.raw.id)
                    ? 'bg-emerald-600 text-white'
                    : 'bg-white/95 text-slate-300 border border-slate-300'
                "
              >
                <Check class="w-3 h-3 stroke-[2.5]" />
              </span>
            </div>

            <div class="text-xs font-bold text-slate-800 leading-snug px-0.5">
              {{ item.cleanName }}
            </div>
          </div>

          <button
            v-if="item.raw.spare_sku"
            type="button"
            class="w-full py-1.5 px-2 rounded-lg text-[11px] font-semibold flex items-center justify-center gap-1 transition border"
            :class="
              isClaimFocus
                ? 'bg-amber-500 hover:bg-amber-600 text-slate-950 border-amber-500 shadow-xs'
                : 'bg-amber-50 hover:bg-amber-100 text-amber-900 border-amber-200/90'
            "
            @click.stop="claimMissingPart(item.raw.spare_sku)"
          >
            <AlertTriangle class="w-3 h-3 shrink-0" :class="isClaimFocus ? 'text-slate-950' : 'text-amber-600'" />
            <span>{{ t('unboxing.missingBtn') }}</span>
          </button>
        </div>
      </div>
    </section>

    <div v-if="voucherError" class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
      {{ voucherError }}
    </div>

    <!-- Fixed Thumb-Zone Bottom CTA -->
    <div class="fixed bottom-0 inset-x-0 flex justify-center bg-white/95 backdrop-blur-md border-t border-slate-200/90 p-3 z-20">
      <div class="w-full max-w-[406px]">
        <button
          type="button"
          class="w-full h-13.5 rounded-2xl bg-slate-900 hover:bg-slate-800 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-md active:scale-[0.99] transition"
          @click="startSteps"
        >
          <span>{{ t('unboxing.startBtn') }}</span>
          <span class="text-xs font-mono text-amber-300">({{ installStepCount }})</span>
          <ArrowRight class="w-4 h-4 text-amber-400" />
        </button>
      </div>
    </div>

    <GuidedCameraModal
      v-model:show="showCamera"
      step-id="__UNBOXING__"
      :spare-sku-hint="missingSku"
      :is-unboxing="true"
      @result="onMissingEvidenceUploaded"
    />
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, ArrowRight, Check, PackageCheck, Sliders } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import HardwarePartVisual from '../components/HardwarePartVisual.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { StepInspectResponse } from '../types/guide'
import { apiIssueVoucher } from '../utils/api'
import { trackEvent } from '../utils/telemetryQueue'

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()
const showCamera = ref(false)
const missingSku = ref<string | null>(null)
const voucherError = ref('')

const isClaimFocus = computed(() => route.query.claim === '1')
const installStepCount = computed(() => store.stepsForScene('unboxing_install').length)

const parsedItems = computed(() => {
  const items = store.activeBatch?.content.unboxing_items || []
  return items.map((raw) => {
    const full = store.tText(raw.name)
    const match = full.match(/([×xX]\s*\d+)\s*$/)
    const qtyBadge = match ? match[1].replace(/\s+/g, '') : ''
    const cleanName = match ? full.slice(0, match.index).trim() : full
    return { raw, cleanName, qtyBadge }
  })
})

const allItemsChecked = computed(() => {
  const items = store.activeBatch?.content.unboxing_items || []
  return items.length > 0 && items.every((i) => store.checkedUnboxingIds.includes(i.id))
})

function contextQuery() {
  const q: Record<string, string> = {}
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function isChecked(id: string) {
  return store.checkedUnboxingIds.includes(id)
}

function toggleItem(id: string) {
  if (isChecked(id)) {
    store.checkedUnboxingIds = store.checkedUnboxingIds.filter((x) => x !== id)
  } else {
    store.checkedUnboxingIds = [...store.checkedUnboxingIds, id]
  }
}

function toggleAllItems() {
  const items = store.activeBatch?.content.unboxing_items || []
  if (allItemsChecked.value) {
    store.checkedUnboxingIds = []
  } else {
    store.checkedUnboxingIds = items.map((i) => i.id)
  }
}

function claimMissingPart(sku: string) {
  missingSku.value = sku
  showCamera.value = true
}

async function onMissingEvidenceUploaded(res: StepInspectResponse) {
  if (!store.product) return
  voucherError.value = ''
  try {
    const voucher = await apiIssueVoucher(
      store.product.session_token,
      () => store.refreshSessionToken(),
      {
        inspectLogId: res.inspect_log_id,
        matchedSpareSku: res.matched_spare_sku || missingSku.value,
        lang: store.lang,
      },
    )
    store.setCurrentVoucher(voucher)
    trackEvent('unboxing_install', 'VOUCHER_ISSUE', '__UNBOXING__')
    router.push({
      path: `/s/${store.product.short_code}/voucher`,
      query: contextQuery(),
    })
  } catch {
    voucherError.value =
      store.lang === 'zh' ? '生成补发口令失败，请检查网络并重传。' : 'Could not issue code, please retry.'
  }
}

function startSteps() {
  if (!store.product) return
  router.push({
    path: `/s/${store.product.short_code}/steps/unboxing_install`,
    query: contextQuery(),
  })
}
</script>
