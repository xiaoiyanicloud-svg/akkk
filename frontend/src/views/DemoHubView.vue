<template>
  <div class="flex-1 flex flex-col pb-10">
    <!-- 1. Minimalist Platform Brand Declaration Header -->
    <section class="bg-white px-4 py-5 border-b border-black/[0.06] space-y-2">
      <div class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[6px] bg-[#F5F6F8] text-[#2563EB] text-[10.5px] font-mono font-semibold">
        <QrCode class="w-3.5 h-3.5" />
        <span>AKKK · HARDWARE SUPPORT OS</span>
      </div>
      <h2 class="text-[19px] font-bold tracking-[-0.02em] text-[#111827] leading-snug m-0">
        贴在机身上的 AI 安装与排障助手
      </h2>
      <p class="text-[12px] text-[#6B7280] leading-relaxed m-0">
        1 机 1 码永久平面贴纸 · 分步安装与接缝自检 · 缺件 4 位口令直补，帮助制造品牌拦截不必要退货。
      </p>
    </section>

    <div class="px-4 pt-4 space-y-5 flex-1">
      <!-- 2. Live Product Sample Showcase -->
      <section class="space-y-2">
        <div class="flex items-center justify-between px-1">
          <h3 class="text-[12px] font-semibold text-[#6B7280] m-0">行业实机样板中心</h3>
          <span class="text-[11px] font-mono text-[#9CA3AF] tabular-nums">{{ items.length }} 款样板</span>
        </div>

        <div v-if="loading" class="space-y-2.5">
          <div class="h-32 rounded-[14px] bg-white border border-black/[0.06] animate-pulse" />
          <div class="h-32 rounded-[14px] bg-white border border-black/[0.06] animate-pulse" />
        </div>

        <div v-else-if="loadError" class="ak-grouped-list p-5 text-center space-y-2.5">
          <div class="text-xs text-[#6B7280]">{{ loadError }}</div>
          <button
            type="button"
            class="px-4 py-2 rounded-[10px] bg-[#111827] text-white text-xs font-semibold cursor-pointer"
            @click="fetchCatalog"
          >
            重新加载样板
          </button>
        </div>

        <div v-else class="space-y-3">
          <article
            v-for="item in items"
            :key="item.id"
            class="ak-grouped-list p-4 space-y-3.5"
          >
            <div class="space-y-1.5">
              <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-1.5 min-w-0">
                  <span class="font-mono text-[11px] font-bold px-2 py-0.5 rounded-[6px] bg-[#111827] text-white shrink-0">
                    {{ item.code }}
                  </span>
                  <span class="px-2 py-0.5 rounded-[6px] bg-[#F5F6F8] text-[#6B7280] text-[10.5px] font-medium truncate">
                    {{ inferCategoryLabel(item) }}
                  </span>
                </div>

                <span
                  class="shrink-0 text-[10.5px] font-semibold px-2 py-0.5 rounded-[6px]"
                  :class="
                    item.compliance_profile === 'AMAZON_PURE_SUPPORT'
                      ? 'bg-[#F3F4F6] text-[#111827]'
                      : 'bg-blue-50 text-[#2563EB]'
                  "
                >
                  {{ item.compliance_profile === 'AMAZON_PURE_SUPPORT' ? '亚马逊纯净隔离' : '国内直连核销' }}
                </span>
              </div>

              <h4 class="text-[15px] font-bold text-[#111827] leading-snug m-0 pt-0.5">
                {{ item.name_i18n.zh || item.name_i18n.en }}
              </h4>

              <div class="flex items-center justify-between gap-2 text-[11.5px] text-[#6B7280]">
                <span class="truncate">{{ item.merchant_name }}</span>
                <span class="shrink-0 font-mono text-[#111827] font-semibold tabular-nums">
                  单台止损 {{ currencySymbol(item.currency) }}{{ item.unit_save_cost }}
                </span>
              </div>
            </div>

            <!-- Three Direct Entries -->
            <div class="space-y-2 pt-1 border-t border-[#F1F3F5]">
              <button
                type="button"
                class="w-full h-11 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white text-xs font-bold flex items-center justify-center gap-1.5 active:scale-[0.99] transition cursor-pointer"
                @click="router.push(`/s/${item.id}`)"
              >
                <Smartphone class="w-3.5 h-3.5" />
                <span>真实扫码体验</span>
                <ArrowRight class="w-3.5 h-3.5" />
              </button>

              <div class="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  class="h-9.5 rounded-[10px] border border-black/[0.08] bg-white hover:bg-[#F5F6F8] text-[#111827] text-xs font-semibold flex items-center justify-center gap-1.5 transition cursor-pointer"
                  @click="router.push({ path: `/s/${item.id}`, query: demoExperienceQuery })"
                >
                  <Eye class="w-3.5 h-3.5 text-[#2563EB]" />
                  <span>预览模式</span>
                </button>

                <button
                  type="button"
                  class="h-9.5 rounded-[10px] border border-black/[0.08] bg-[#F5F6F8] hover:bg-black/[0.06] text-[#111827] text-xs font-semibold flex items-center justify-center gap-1.5 transition cursor-pointer"
                  @click="openSticker(item)"
                >
                  <Printer class="w-3.5 h-3.5 text-[#6B7280]" />
                  <span>印刷贴纸预览</span>
                </button>
              </div>
            </div>
          </article>
        </div>
      </section>

      <!-- 3. Restrained Merchant Workbench Portal (Non-Prod Demo Notice) -->
      <section class="space-y-1.5">
        <div class="flex items-center justify-between px-1">
          <h3 class="text-[12px] font-semibold text-[#6B7280] m-0">商家端核销与省钱账本</h3>
          <span class="text-[10.5px] text-[#9CA3AF]">非生产演示环境</span>
        </div>

        <div class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
          <a
            :href="adminPortalUrl"
            target="_blank"
            rel="noopener"
            class="px-3.5 py-3 flex items-center justify-between gap-3 hover:bg-[#F9FAFB] transition"
          >
            <div class="min-w-0">
              <div class="text-[13px] font-semibold text-[#111827]">打开 PC 商家工作台</div>
              <div class="text-[11px] text-[#6B7280] mt-0.5 truncate">
                10 秒输 4 位口令核销 · 真实财务三栏净省账本 · 贴纸部署
              </div>
            </div>
            <ExternalLink class="w-4 h-4 text-[#2563EB] shrink-0" />
          </a>

          <div class="px-3.5 py-2.5 bg-[#F9FAFB]/70 text-[11px] text-[#6B7280] leading-relaxed">
            <span class="font-medium text-[#111827]">体验账号（密码 akkk2026）：</span>
            <span class="font-mono">purespring_boss / purespring_cs · nordheat_boss</span>
          </div>
        </div>
      </section>
    </div>

    <StickerPreviewModal
      v-model:show="showStickerModal"
      :short-code="stickerTarget.code"
      :compliance="stickerTarget.compliance"
    />
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, ExternalLink, Eye, Printer, QrCode, Smartphone } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import StickerPreviewModal from '../components/StickerPreviewModal.vue'
import type { H5CatalogItem } from '../types/guide'
import { apiFetchH5Catalog } from '../utils/api'

const router = useRouter()
const demoExperienceQuery = { demo: '1', preview: '1' }
const items = ref<H5CatalogItem[]>([])
const loading = ref(true)
const loadError = ref('')
const showStickerModal = ref(false)
const stickerTarget = reactive({ code: '', compliance: 'STANDARD_DIRECT' })

const adminPortalUrl = computed(() => {
  const configured = String(import.meta.env.VITE_ADMIN_BASE_URL || '').trim()
  if (configured) return configured
  if (typeof window !== 'undefined' && ['5173', '4173'].includes(window.location.port)) {
    return `${window.location.protocol}//${window.location.hostname}:5174`
  }
  return '/admin'
})

function inferCategoryLabel(item: H5CatalogItem): string {
  const txt = `${item.code} ${item.name_i18n.zh || ''} ${item.name_i18n.en || ''}`.toLowerCase()
  if (txt.includes('ro') || txt.includes('净水') || txt.includes('purifier')) return '厨下净水'
  if (txt.includes('heater') || txt.includes('暖风') || txt.includes('5kw')) return '驻车柴暖'
  if (txt.includes('coffee') || txt.includes('咖啡') || txt.includes('espresso')) return '商用咖啡'
  return '机电设备'
}

function currencySymbol(currency: string): string {
  if (currency === 'USD') return '$'
  if (currency === 'EUR') return '€'
  return '¥'
}

function openSticker(item: H5CatalogItem) {
  stickerTarget.code = item.id
  stickerTarget.compliance = item.compliance_profile
  showStickerModal.value = true
}

async function fetchCatalog() {
  loading.value = true
  loadError.value = ''
  try {
    items.value = await apiFetchH5Catalog()
  } catch {
    loadError.value = '样板目录加载失败，请检查后端服务是否正常运行'
  } finally {
    loading.value = false
  }
}

onMounted(fetchCatalog)
</script>
