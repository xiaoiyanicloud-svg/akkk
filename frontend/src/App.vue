<template>
  <div class="min-h-screen bg-[#e5e7eb] flex justify-center">
    <div
      class="w-full max-w-[430px] min-h-screen bg-[#f3f4f6] shadow-2xl flex flex-col relative overflow-x-hidden border-x border-slate-300/70"
    >
      <!-- Authentic Consumer Hardware Support Header -->
      <header
        v-if="!isSystemRoute && store.product"
        class="bg-white/95 backdrop-blur-md border-b border-slate-200/90 px-3.5 py-2.5 sticky top-0 z-30 flex items-center justify-between gap-2"
      >
        <div class="flex items-center gap-2.5 min-w-0">
          <button
            v-if="route.name !== 'landing'"
            type="button"
            aria-label="Back to product home"
            class="h-8 pl-2 pr-2.5 rounded-xl border border-slate-200 bg-slate-50 hover:bg-slate-100 active:scale-95 transition flex items-center gap-0.5 text-slate-800 shrink-0"
            @click="goProductHome"
          >
            <ChevronLeft class="w-4 h-4 text-slate-600" />
            <span class="text-xs font-semibold">
              {{ store.lang === 'zh' ? '主页' : store.lang === 'de' ? 'Start' : 'Home' }}
            </span>
          </button>
          <div
            v-else
            class="w-9 h-9 rounded-xl bg-slate-900 text-white flex items-center justify-center font-mono text-xs font-bold tracking-tight shrink-0 shadow-xs"
          >
            {{ brandInitial }}
          </div>

          <div class="min-w-0">
            <div class="flex items-center gap-1.5">
              <span class="text-[11px] font-medium text-slate-500 truncate">
                {{ route.name === 'landing' ? store.tText(store.product.brand_name) : subpageLabel }}
              </span>
              <span class="text-[10px] font-mono font-semibold px-1.5 py-0.2 rounded bg-slate-100 text-slate-700 border border-slate-200 shrink-0">
                {{ store.product.model_code }}
              </span>
              <ShieldCheck
                v-if="store.isAmazonPure"
                class="w-3.5 h-3.5 text-emerald-600 shrink-0"
                :title="t('demo.amazonLockTag')"
              />
            </div>
            <h1 class="text-[13px] font-bold text-slate-900 truncate leading-tight mt-0.5">
              {{ store.tText(store.product.product_name) }}
            </h1>
          </div>
        </div>

        <div class="flex items-center gap-1.5 shrink-0">
          <!-- Saved 4-Char Voucher Quick Pill on Subpages -->
          <button
            v-if="store.currentVoucher && route.name !== 'voucher'"
            type="button"
            class="h-7 px-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-700 text-[10px] font-mono font-bold flex items-center gap-1 hover:bg-blue-100 transition"
            @click="goVoucher"
          >
            <Ticket class="w-3 h-3" />
            <span>{{ store.currentVoucher.voucher_no }}</span>
          </button>

          <!-- Language Segmented Control -->
          <div class="flex items-center bg-slate-100 border border-slate-200/90 p-0.5 rounded-lg">
            <button
              v-for="l in availableLangs"
              :key="l"
              type="button"
              class="px-1.5 py-1 rounded-md text-[10px] font-mono font-bold uppercase transition"
              :class="
                store.lang === l
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-500 hover:text-slate-800'
              "
              @click="store.setLanguage(l)"
            >
              {{ l === 'zh' ? '中' : l }}
            </button>
          </div>
        </div>
      </header>

      <!-- System Header for Demo Showcase Hub & Mobile Magic Confirm -->
      <header
        v-else-if="isSystemRoute"
        class="bg-slate-900 text-white px-4 py-3 flex items-center justify-between sticky top-0 z-30"
      >
        <div class="flex items-center gap-2">
          <Cpu class="w-4 h-4 text-amber-400" />
          <span class="text-xs font-semibold tracking-wide">
            {{ route.name === 'magic-confirm' ? '手机 1 秒核销签单' : 'AKKK · 硬件智能售后样板站' }}
          </span>
        </div>
        <router-link
          v-if="route.name !== 'demo'"
          to="/demo"
          class="text-[11px] font-medium text-slate-300 hover:text-white px-2 py-1 rounded border border-slate-700"
        >
          Demo Hub
        </router-link>
      </header>

      <!-- Route Content -->
      <main class="flex-1 flex flex-col">
        <div v-if="!isSystemRoute && store.loading && !store.product" class="p-3.5 space-y-3">
          <div class="h-28 rounded-2xl bg-slate-200/75 animate-pulse" />
          <div class="h-32 rounded-2xl bg-slate-200/75 animate-pulse" />
          <div class="h-44 rounded-2xl bg-slate-200/75 animate-pulse" />
        </div>

        <div
          v-else-if="!isSystemRoute && store.error"
          class="p-5 m-4 ak-card rounded-2xl space-y-3 text-center"
        >
          <div class="w-11 h-11 rounded-full bg-amber-50 border border-amber-200 mx-auto flex items-center justify-center">
            <AlertTriangle class="w-5 h-5 text-amber-600" />
          </div>
          <div class="text-sm font-bold text-slate-900">
            {{ store.errorCode === 403 ? '说明书正在审核发布中' : '页面加载异常' }}
          </div>
          <p class="text-xs text-slate-500 leading-relaxed">{{ store.error }}</p>
          <div class="flex gap-2 justify-center pt-1">
            <button
              type="button"
              class="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold"
              @click="reloadCurrentProduct"
            >
              重新加载
            </button>
            <button
              v-if="store.errorCode === 403"
              type="button"
              class="px-4 py-2 rounded-xl border border-slate-300 bg-slate-50 text-slate-800 text-xs font-semibold"
              @click="previewDraftProduct"
            >
              预览待发布草稿 (?preview=1)
            </button>
          </div>
        </div>

        <router-view v-else />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, ChevronLeft, Cpu, ShieldCheck, Ticket } from 'lucide-vue-next'
import { computed, watch, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useGuideStore } from './stores/useGuideStore'
import type { LangCode } from './types/guide'

const route = useRoute()
const router = useRouter()
const store = useGuideStore()
const { t } = useI18n()

const isSystemRoute = computed(() => route.name === 'demo' || route.name === 'magic-confirm')

const activeCode = computed(() => (route.params.shortCode as string) || '')

const brandInitial = computed(() => {
  const name = store.tText(store.product?.brand_name) || 'AK'
  return name.slice(0, 2).toUpperCase()
})

const subpageLabel = computed(() => {
  const l = store.lang
  const rn = String(route.name || '')
  if (rn === 'unboxing') return l === 'zh' ? '配件与环境核对' : l === 'de' ? 'Teile-Check' : 'Parts & Fit'
  if (rn === 'steps') {
    const sc = String(route.params.scene || '')
    if (sc === 'daily_operation') return l === 'zh' ? '日常使用与保养' : l === 'de' ? 'Betrieb & Pflege' : 'Care Guide'
    return l === 'zh' ? '分步安装向导' : l === 'de' ? 'Aufbau-Schritte' : 'Guided Setup'
  }
  if (rn === 'faults') return l === 'zh' ? '故障自查与补件' : l === 'de' ? 'Fehlerhilfe' : 'Troubleshooting'
  if (rn === 'voucher') return l === 'zh' ? '官方补发凭证' : l === 'de' ? 'Service-Code' : 'Support Code'
  return store.tText(store.product?.brand_name)
})

const availableLangs = computed<LangCode[]>(() => {
  const langs = store.activeBatch?.content.supported_langs
  return langs && langs.length ? langs : ['zh', 'en']
})

function preservedContextQuery() {
  const q: Record<string, string> = {}
  if (route.query.demo === '1' || store.demoFixturesEnabled) {
    if (route.query.demo === '1') q.demo = '1'
  }
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function goProductHome() {
  if (!store.product) return
  router.push({ path: `/s/${store.product.short_code}`, query: preservedContextQuery() })
}

function goVoucher() {
  if (!store.product) return
  router.push({ path: `/s/${store.product.short_code}/voucher`, query: preservedContextQuery() })
}

watch(
  [activeCode, isSystemRoute, () => route.query.preview, () => route.query.demo],
  async ([code, sys, qPrev, qDemo]) => {
    if (sys || !code) return
    const preview = qPrev === '1' ? 1 : undefined
    const demo = qDemo === '1' || qPrev === '1'
    if (!store.product || store.product.short_code !== code) {
      await store.initProduct(code, { preview, demo })
    } else if (demo) {
      store.demoFixturesEnabled = true
    }
  },
  { immediate: true },
)

function reloadCurrentProduct() {
  if (!activeCode.value) return
  store.initProduct(activeCode.value, {
    preview: route.query.preview === '1' ? 1 : undefined,
    demo: route.query.demo === '1' || route.query.preview === '1',
  })
}

function previewDraftProduct() {
  if (!activeCode.value) return
  router.replace({ query: { ...route.query, preview: '1' } })
  store.initProduct(activeCode.value, { preview: 1, demo: true })
}

watchEffect(() => {
  if (typeof document === 'undefined') return
  if (route.name === 'demo') {
    document.title = 'AKKK · Hardware Support Demo Hub'
    return
  }
  if (route.name === 'magic-confirm') {
    document.title = 'AKKK · Quick Confirm Voucher'
    return
  }
  if (store.product) {
    const pName = store.tText(store.product.product_name)
    const suffix =
      store.lang === 'zh'
        ? '安装与售后指南'
        : store.lang === 'de'
          ? 'Aufbau & Service'
          : 'Setup & Support'
    document.title = `${store.product.model_code} · ${pName} — ${suffix}`
    document.documentElement.lang = store.lang === 'zh' ? 'zh-CN' : store.lang
  }
})
</script>
