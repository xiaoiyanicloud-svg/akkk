<template>
  <div class="p-4 space-y-5 pb-12">
    <div class="bg-white rounded-2xl border border-stone-200 p-4 space-y-2">
      <div class="inline-flex items-center gap-1.5 text-[11px] font-mono font-semibold text-blue-700 bg-blue-50 px-2 py-0.5 rounded">
        <QrCode class="w-3.5 h-3.5" />
        <span>V5.2 LIVE DEMO HUB</span>
      </div>
      <h2 class="text-base font-bold text-zinc-900">实机交互体验与管理后台入口</h2>
      <p class="text-xs text-zinc-500 leading-relaxed">
        C端扫码页面已剥离所有开发演示栏，纯享工业级硬件售后体验。可由此进入各真机样板、打印贴纸或 PC 商家工作台。
      </p>
    </div>

    <!-- Dynamic Product Sample Catalog from SQLite/PG -->
    <div class="space-y-2.5">
      <div class="flex items-center justify-between px-1">
        <span class="text-xs font-semibold text-zinc-600 uppercase tracking-wider">可用真机扫码样板</span>
        <span class="text-[11px] font-mono text-zinc-400">{{ items.length }} SKUs</span>
      </div>

      <div v-if="loading" class="space-y-2.5">
        <div class="h-24 rounded-2xl bg-stone-200 animate-pulse" />
        <div class="h-24 rounded-2xl bg-stone-200 animate-pulse" />
      </div>

      <div
        v-for="item in items"
        :key="item.short_code"
        class="bg-white rounded-2xl border border-stone-200 p-4 space-y-3 hover:border-zinc-400 transition"
      >
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <div class="flex items-center gap-1.5">
              <span class="font-mono text-[11px] font-bold px-1.5 py-0.5 rounded bg-zinc-900 text-white">
                {{ item.model_code }}
              </span>
              <span
                class="text-[10px] font-semibold px-1.5 py-0.5 rounded border"
                :class="item.compliance_profile === 'AMAZON_PURE_SUPPORT' ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-blue-50 text-blue-700 border-blue-200'"
              >
                {{ item.compliance_profile === 'AMAZON_PURE_SUPPORT' ? 'Amazon 合规隔离' : '国内直连核销' }}
              </span>
            </div>
            <h3 class="text-sm font-bold text-zinc-900 mt-1.5 truncate">
              {{ item.name_i18n.zh || item.name_i18n.en }}
            </h3>
            <p class="text-[11px] text-zinc-500">
              {{ item.brand_name_i18n.zh || item.brand_name_i18n.en }} · 单台退货损失基准 {{ item.currency }} {{ item.unit_return_loss }}
            </p>
          </div>
        </div>

        <div class="flex items-center gap-2">
          <button
            type="button"
            class="flex-1 h-10 rounded-xl bg-zinc-900 text-white text-xs font-semibold flex items-center justify-center gap-1.5 hover:bg-zinc-800"
            @click="router.push(`/s/${item.short_code}?demo=1`)"
          >
            <Smartphone class="w-3.5 h-3.5" />
            <span>演示体验（含模拟核验）</span>
            <ArrowRight class="w-3.5 h-3.5" />
          </button>

          <button
            type="button"
            class="h-10 px-3 rounded-xl border border-stone-300 bg-white text-zinc-700 text-xs font-semibold hover:bg-stone-50"
            @click="router.push(`/s/${item.short_code}`)"
          >
            真实买家视角
          </button>

          <button
            type="button"
            class="h-10 px-3 rounded-xl border border-stone-300 bg-stone-50 text-zinc-700 text-xs font-semibold flex items-center gap-1 hover:bg-stone-100"
            @click="openSticker(item)"
          >
            <Printer class="w-3.5 h-3.5" />
            <span>SVG 贴纸</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Merchant & SuperAdmin Portals -->
    <div class="bg-white rounded-2xl border border-stone-200 p-4 space-y-3">
      <div class="text-xs font-semibold text-zinc-600 uppercase tracking-wider">B端工作台与超管运维</div>

      <a
        href="http://localhost:5174"
        target="_blank"
        class="w-full p-3.5 rounded-xl bg-blue-600 text-white flex items-center justify-between gap-2 hover:bg-blue-700 transition"
      >
        <div>
          <div class="text-sm font-bold">商家 PC 核销与省钱账本后台 (Naive UI)</div>
          <div class="text-[11px] text-blue-100 mt-0.5">演示账号：demo_cn / demo_global · 密码 akkk2026</div>
        </div>
        <ExternalLink class="w-4 h-4 shrink-0" />
      </a>

      <a
        href="http://127.0.0.1:8000/sys-admin"
        target="_blank"
        class="w-full p-3 rounded-xl border border-stone-200 bg-stone-50 text-zinc-800 flex items-center justify-between gap-2 hover:bg-stone-100 transition"
      >
        <div>
          <div class="text-xs font-bold">SQLAdmin 开源运维超管台 (7张数据表)</div>
          <div class="text-[11px] text-zinc-500 mt-0.5">superadmin / akkk-admin-2026</div>
        </div>
        <ExternalLink class="w-4 h-4 text-zinc-400 shrink-0" />
      </a>
    </div>

    <StickerPreviewModal
      v-model:show="showStickerModal"
      :short-code="stickerTarget.code"
      :compliance="stickerTarget.compliance"
    />
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, ExternalLink, Printer, QrCode, Smartphone } from 'lucide-vue-next'
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import StickerPreviewModal from '../components/StickerPreviewModal.vue'
import type { DemoCatalogItem } from '../types/guide'
import { apiFetchDemoCatalog } from '../utils/api'

const router = useRouter()
const items = ref<DemoCatalogItem[]>([])
const loading = ref(true)
const showStickerModal = ref(false)
const stickerTarget = reactive({ code: '', compliance: 'STANDARD_DIRECT' })

function openSticker(item: DemoCatalogItem) {
  stickerTarget.code = item.short_code
  stickerTarget.compliance = item.compliance_profile
  showStickerModal.value = true
}

onMounted(async () => {
  try {
    items.value = await apiFetchDemoCatalog()
  } finally {
    loading.value = false
  }
})
</script>
