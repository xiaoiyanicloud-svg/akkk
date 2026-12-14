<template>
  <div v-if="store.product && store.activeBatch" class="p-4 space-y-5 pb-28">
    <div class="space-y-1">
      <div class="text-[11px] font-mono uppercase tracking-wider text-zinc-400">PRE-CHECK · STEP 00</div>
      <h2 class="text-lg font-bold text-zinc-900 tracking-tight">{{ t('unboxing.title') }}</h2>
      <p class="text-xs text-zinc-500">{{ t('unboxing.tip') }}</p>
    </div>

    <!-- Unboxing Parts Verification Grid -->
    <div class="grid grid-cols-2 gap-2.5">
      <div
        v-for="item in store.activeBatch.content.unboxing_items"
        :key="item.id"
        class="rounded-2xl border p-2.5 bg-white flex flex-col justify-between gap-2.5 transition cursor-pointer"
        :class="isChecked(item.id) ? 'border-emerald-600 ring-1 ring-emerald-600/20 bg-emerald-50/20' : 'border-stone-200 hover:border-zinc-300'"
        @click="toggleItem(item.id)"
      >
        <div class="space-y-2">
          <div class="relative rounded-xl overflow-hidden bg-stone-100 border border-stone-200/70">
            <img :src="item.thumb_url" alt="" class="w-full h-24 object-cover" />
            <span
              class="absolute top-2 right-2 w-6 h-6 rounded-full flex items-center justify-center transition shadow-xs"
              :class="isChecked(item.id) ? 'bg-emerald-600 text-white' : 'bg-white/95 text-zinc-300 border border-stone-300'"
            >
              <Check class="w-3.5 h-3.5 stroke-[2.5]" />
            </span>
          </div>
          <div class="text-xs font-semibold text-zinc-800 leading-snug px-0.5">
            {{ store.tText(item.name) }}
          </div>
        </div>

        <button
          v-if="item.spare_sku"
          type="button"
          class="w-full py-1.5 px-2 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-200 text-[11px] font-semibold flex items-center justify-center gap-1"
          @click.stop="claimMissingPart(item.spare_sku)"
        >
          <AlertTriangle class="w-3 h-3 text-amber-600 shrink-0" />
          <span>{{ t('unboxing.missingBtn') }}</span>
        </button>
      </div>
    </div>

    <!-- Spec Variant Selector -->
    <div v-if="store.activeBatch.content.spec_options.length" class="space-y-2.5 pt-1">
      <h3 class="text-xs font-semibold text-zinc-600 uppercase tracking-wider">{{ t('unboxing.specTitle') }}</h3>
      <div class="space-y-2">
        <button
          v-for="sp in store.activeBatch.content.spec_options"
          :key="sp.key"
          type="button"
          class="w-full px-3.5 py-3 rounded-xl border text-left text-sm font-semibold flex items-center justify-between transition"
          :class="
            store.selectedSpec === sp.key
              ? 'border-zinc-900 bg-white text-zinc-900 ring-1 ring-zinc-900'
              : 'border-stone-200 bg-white/70 text-zinc-600'
          "
          @click="store.selectedSpec = sp.key"
        >
          <span>{{ store.tText(sp.label) }}</span>
          <span
            class="w-5 h-5 rounded-full flex items-center justify-center border"
            :class="store.selectedSpec === sp.key ? 'bg-zinc-900 border-zinc-900 text-white' : 'border-stone-300'"
          >
            <Check v-if="store.selectedSpec === sp.key" class="w-3 h-3" />
          </span>
        </button>
      </div>
    </div>

    <div v-if="voucherError" class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
      {{ voucherError }}
    </div>

    <!-- Thumb-Friendly Fixed Bottom Action Bar -->
    <div class="fixed bottom-0 inset-x-0 flex justify-center bg-white/95 backdrop-blur-md border-t border-stone-200 p-3 z-20">
      <button
        type="button"
        class="w-full max-w-[416px] h-14 rounded-2xl bg-zinc-900 hover:bg-zinc-800 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-sm active:scale-[0.99] transition"
        @click="startSteps"
      >
        <span>{{ t('unboxing.startBtn') }}</span>
        <ChevronRight class="w-4 h-4" />
      </button>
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
import { AlertTriangle, Check, ChevronRight } from 'lucide-vue-next'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { StepInspectResponse } from '../types/guide'
import { apiIssueVoucher } from '../utils/api'
import { trackEvent } from '../utils/telemetryQueue'

const { t } = useI18n()
const store = useGuideStore()
const router = useRouter()
const showCamera = ref(false)
const missingSku = ref<string | null>(null)
const voucherError = ref('')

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
    router.push(`/s/${store.product.short_code}/voucher`)
  } catch {
    voucherError.value = store.lang === 'zh' ? '生成补发口令失败，请检查网络并重传。' : 'Could not issue code, please retry.'
  }
}

function startSteps() {
  if (!store.product) return
  router.push(`/s/${store.product.short_code}/steps/unboxing_install`)
}
</script>
