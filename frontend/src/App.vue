<template>
  <div class="min-h-screen bg-[#e9e8e4] flex justify-center">
    <div class="w-full max-w-[440px] min-h-screen bg-[#f5f5f4] shadow-xl flex flex-col relative overflow-x-hidden border-x border-stone-200/80">
      <!-- Authentic Hardware Manufacturer Support Header (ZERO Demo Developer Bar on Buyer Pages) -->
      <header
        v-if="!isSystemRoute && store.product"
        class="bg-white/95 backdrop-blur-md border-b border-stone-200 px-4 py-3 sticky top-0 z-30 flex items-center justify-between gap-2.5"
      >
        <div class="flex items-center gap-2.5 min-w-0">
          <button
            v-if="route.name !== 'landing'"
            type="button"
            aria-label="Back to product home"
            class="w-8 h-8 rounded-lg border border-stone-200 bg-stone-50 flex items-center justify-center text-zinc-700 hover:bg-stone-100 shrink-0"
            @click="router.push(`/s/${store.product.short_code}`)"
          >
            <ChevronLeft class="w-4 h-4" />
          </button>
          <div
            v-else
            class="w-8 h-8 rounded-lg bg-zinc-900 text-white flex items-center justify-center font-mono text-xs font-bold tracking-tight shrink-0"
          >
            {{ brandInitial }}
          </div>

          <div class="min-w-0">
            <div class="flex items-center gap-1.5">
              <span class="text-[11px] font-semibold text-zinc-600 truncate">
                {{ store.tText(store.product.brand_name) }}
              </span>
              <span class="text-[10px] font-mono px-1.5 py-0.2 rounded bg-stone-100 text-zinc-700 border border-stone-200 shrink-0">
                {{ store.product.model_code }}
              </span>
              <ShieldCheck
                v-if="store.isAmazonPure"
                class="w-3.5 h-3.5 text-emerald-600 shrink-0"
                :title="t('demo.amazonLockTag')"
              />
            </div>
            <h1 class="text-[13px] font-semibold text-zinc-900 truncate leading-tight mt-0.5">
              {{ store.tText(store.product.product_name) }}
            </h1>
          </div>
        </div>

        <!-- Discreet Language Segmented Pill -->
        <div class="flex items-center bg-stone-100 border border-stone-200 p-0.5 rounded-lg shrink-0">
          <button
            v-for="l in availableLangs"
            :key="l"
            type="button"
            class="px-1.5 py-1 rounded-md text-[10px] font-mono font-semibold uppercase transition"
            :class="store.lang === l ? 'bg-white text-zinc-900 shadow-xs' : 'text-zinc-500 hover:text-zinc-800'"
            @click="store.setLanguage(l)"
          >
            {{ l === 'zh' ? '中' : l }}
          </button>
        </div>
      </header>

      <!-- Minimal Brand Header for Showcase Hub & Mobile Magic Confirm -->
      <header
        v-else-if="isSystemRoute"
        class="bg-zinc-900 text-white px-4 py-3 flex items-center justify-between sticky top-0 z-30"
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
          class="text-[11px] font-medium text-zinc-300 hover:text-white px-2 py-1 rounded border border-zinc-700"
        >
          Demo Hub
        </router-link>
      </header>

      <!-- Route Content -->
      <main class="flex-1 flex flex-col">
        <div v-if="!isSystemRoute && store.loading && !store.product" class="p-4 space-y-3">
          <div class="h-11 rounded-xl bg-stone-200/70 animate-pulse" />
          <div class="h-24 rounded-2xl bg-stone-200/70 animate-pulse" />
          <div class="h-24 rounded-2xl bg-stone-200/70 animate-pulse" />
          <div class="h-24 rounded-2xl bg-stone-200/70 animate-pulse" />
        </div>

        <div v-else-if="!isSystemRoute && store.error" class="p-5 m-4 bg-white rounded-2xl border border-stone-200 space-y-3 text-center">
          <div class="w-11 h-11 rounded-full bg-amber-50 border border-amber-200 mx-auto flex items-center justify-center">
            <AlertTriangle class="w-5 h-5 text-amber-600" />
          </div>
          <div class="text-sm font-bold text-zinc-900">
            {{ store.errorCode === 403 ? '说明书正在审核发布中' : '页面加载异常' }}
          </div>
          <p class="text-xs text-zinc-500 leading-relaxed">{{ store.error }}</p>
          <div class="flex gap-2 justify-center pt-1">
            <button
              type="button"
              class="px-4 py-2 rounded-xl bg-zinc-900 text-white text-xs font-semibold"
              @click="reloadCurrentProduct"
            >
              重新加载
            </button>
            <button
              v-if="store.errorCode === 403"
              type="button"
              class="px-4 py-2 rounded-xl border border-stone-300 bg-stone-50 text-zinc-800 text-xs font-semibold"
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
import { AlertTriangle, ChevronLeft, Cpu, ShieldCheck } from 'lucide-vue-next'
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

const availableLangs = computed<LangCode[]>(() => {
  const langs = store.activeBatch?.content.supported_langs
  return langs && langs.length ? langs : ['zh', 'en']
})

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
