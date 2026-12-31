<template>
  <div class="min-h-screen bg-[#e5e7eb] flex justify-center">
    <div
      class="w-full min-h-screen bg-[#F5F6F8] flex flex-col relative overflow-x-clip border-x border-[#EAECF0]"
      :class="published ? 'max-w-[900px]' : 'max-w-[430px]'"
    >
      <!-- Minimalist Frosted Glass Top Bar -->
      <header
        v-if="!isSystemRoute && store.product && !published"
        class="bg-white/90 backdrop-blur-md border-b border-black/[0.06] px-4 sticky top-0 z-30 flex items-center justify-between gap-2"
        :class="isPrimaryTabRoute ? 'h-11' : 'h-12'"
      >
        <!-- Left: Restrained Brand Emblem + Title (Tab routes) OR Back Arrow + Title (Subpages) -->
        <div class="flex items-center gap-2 min-w-0 flex-1">
          <template v-if="isPrimaryTabRoute">
            <div
              class="w-5 h-5 rounded-[6px] bg-[#111827] text-white flex items-center justify-center font-mono text-[9.5px] font-bold tracking-tight shrink-0"
            >
              {{ brandInitial }}
            </div>
            <h1 class="min-w-0 flex-1 truncate text-[13px] font-semibold text-[#111827] tracking-[-0.01em] leading-tight">
              {{ shortHeaderTitle }}
            </h1>
          </template>

          <template v-else>
            <button
              type="button"
              aria-label="Back"
              class="w-8 h-8 -ml-1.5 rounded-[10px] flex items-center justify-center text-[#111827] hover:bg-black/[0.04] active:scale-95 transition shrink-0"
              @click="goBackFromSubpage"
            >
              <ArrowLeft class="w-4.5 h-4.5" />
            </button>
            <h1 class="text-[15px] font-bold text-[#111827] whitespace-nowrap leading-none">
              {{ subpageLabel }}
            </h1>
          </template>
        </div>

        <!-- Right: Borderless Minimalist Language Capsule (Primary Tabs) OR Progress Number (Subpages) -->
        <div v-if="isPrimaryTabRoute" ref="langMenuRef" class="relative shrink-0">
          <button
            type="button"
            aria-label="Switch language"
            class="h-7 px-2.5 rounded-full bg-black/[0.04] hover:bg-black/[0.07] active:scale-[0.97] text-[#374151] text-[11px] font-semibold flex items-center gap-1 transition"
            @click="langOpen = !langOpen"
          >
            <Globe class="w-3 h-3 text-[#6B7280]" />
            <span>{{ langLabel(store.lang) }}</span>
            <ChevronDown class="w-2.5 h-2.5 text-[#9CA3AF]" />
          </button>

          <div
            v-if="langOpen"
            class="absolute right-0 mt-1.5 w-28 rounded-[12px] bg-white/95 backdrop-blur-md border border-black/[0.08] shadow-[0_8px_24px_rgba(17,24,39,0.08)] py-1 z-50"
          >
            <button
              v-for="l in availableLangs"
              :key="l"
              type="button"
              class="w-full px-3 py-2 text-left text-xs font-semibold flex items-center justify-between transition"
              :class="store.lang === l ? 'text-[#2563EB] bg-blue-50/50' : 'text-[#111827] hover:bg-[#F5F6F8]'"
              @click="selectLang(l)"
            >
              <span>{{ langFullName(l) }}</span>
              <span class="font-mono text-[10px] uppercase">{{ langLabel(l) }}</span>
            </button>
          </div>
        </div>

        <span
          v-else-if="store.subpageRightText"
          class="text-xs font-mono font-semibold text-[#6B7280] tabular-nums shrink-0"
        >
          {{ store.subpageRightText }}
        </span>
      </header>

      <!-- System Header for Demo Showcase Hub & Mobile Magic Confirm -->
      <header
        v-else-if="isSystemRoute"
        class="bg-[#111827] text-white px-4 py-3 flex items-center justify-between sticky top-0 z-30"
      >
        <div class="flex items-center gap-2">
          <Cpu class="w-4 h-4 text-amber-400" />
          <span class="text-xs font-semibold tracking-wide">
            {{ route.name === 'magic-confirm' ? (store.lang === 'zh' ? '手机 1 秒核销签单' : 'Quick Claim Confirm') : (store.lang === 'zh' ? '一物一灵 · 产品指南' : 'AKKK · Product Guide') }}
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

      <!-- Route Content (>= 80px + safe-area bottom clearance on primary 4-Tab views) -->
      <main class="flex-1 flex flex-col" :class="showBottomTabs ? 'pb-[calc(80px+env(safe-area-inset-bottom))]' : ''">
        <div v-if="!isSystemRoute && store.loading && !store.product" class="space-y-4">
          <div class="h-20 bg-white border-b border-black/[0.06] animate-pulse" />
          <div class="px-4 space-y-4">
            <div class="h-24 rounded-[14px] bg-slate-200/80 animate-pulse" />
            <div class="h-48 rounded-[14px] bg-white/80 border border-black/[0.05] animate-pulse" />
          </div>
        </div>

        <div
          v-else-if="!isSystemRoute && store.error"
          class="p-5 m-4 ak-card rounded-[16px] space-y-3 text-center"
        >
          <div class="w-11 h-11 rounded-full bg-amber-50 border border-amber-200 mx-auto flex items-center justify-center">
            <AlertTriangle class="w-5 h-5 text-amber-600" />
          </div>
          <div class="text-sm font-bold text-[#111827]">
            {{
              store.errorCode === 423
                ? (store.lang === 'zh' ? '该产品指南已暂停分发' : 'Guide Temporarily Suspended')
                : store.errorCode === 409
                  ? (store.lang === 'zh' ? '内容待重新确认' : 'Guide Pending Verification')
                  : store.errorCode === 410
                    ? (store.lang === 'zh' ? '该二维码入口已停用' : 'QR Entry Retired')
                    : store.errorCode === 403
                      ? (store.lang === 'zh' ? '说明书正在审核发布中' : store.lang === 'de' ? 'Anleitung wird geprüft' : 'Guide Pending Review')
                      : (store.lang === 'zh' ? '页面加载异常' : store.lang === 'de' ? 'Ladefehler' : 'Unable to Load Guide')
            }}
          </div>
          <p class="text-xs text-[#6B7280] leading-relaxed">{{ store.error }}</p>
          <p v-if="[403, 404, 409, 423, 410].includes(store.errorCode || 0)" class="text-sm leading-relaxed">
            {{ store.lang === 'zh'
              ? '请回到原购买平台联系店铺客服。没有原订单，可请下单人代问。'
              : store.lang === 'de'
                ? 'Bitte wenden Sie sich über die ursprüngliche Bestellplattform an den Händler.'
                : 'Please contact official support via your original purchase platform. If gifted, ask the buyer to message.' }}
          </p>
            <div class="flex gap-2 justify-center pt-1">
            <button
              type="button"
              class="px-4 py-2 rounded-[10px] bg-[#111827] text-white text-xs font-semibold"
              @click="reloadCurrentProduct"
            >
              {{ store.lang === 'zh' ? '重新加载' : store.lang === 'de' ? 'Neu laden' : 'Reload' }}
            </button>
          </div>
        </div>

        <section v-else-if="!isSystemRoute && !published && store.product && store.batchPending && route.name !== 'voucher'"
          class="space-y-3 p-4">
          <h2 class="text-base font-bold">{{ store.lang === 'zh' ? '请核对产品批次' : store.lang === 'de' ? 'Version prüfen' : 'Check your version' }}</h2>
          <p class="text-sm text-[#4B5563]">{{ store.lang === 'zh' ? '请对照实物或包装标识。找不到一致的批次时，请先联系店铺。' : store.lang === 'de'
            ? 'Angabe mit der Verpackung vergleichen. Bei Fragen den Händler kontaktieren.' : 'Match the code on the item or package. If unsure, ask your seller.' }}</p>
          <button v-for="batch in store.product.batches" :key="batch.guide_id" type="button"
            class="flex w-full items-center gap-3 min-h-14 rounded-xl border border-[#EAECF0] bg-white p-3 text-left text-sm"
            @click="chooseBatch(batch.guide_id)">
            <img v-if="batch.batch_thumb_url" :src="batch.batch_thumb_url" alt="" class="w-14 h-14 rounded-lg object-contain" />
            <span class="min-w-0 break-words"><b>{{ batch.batch_code }}</b> · {{ store.tText(batch.batch_label_i18n) }}</span>
          </button>
          <p class="text-sm leading-relaxed text-[#4B5563]">{{ contactSeller(store.lang) }}</p>
        </section>

        <section v-else-if="!isSystemRoute && !published && store.product && store.needsSpec && route.name === 'steps'"
          class="space-y-3 p-4">
          <h2 class="text-base font-bold">{{ store.lang === 'zh' ? '请先核对规格' : store.lang === 'de' ? 'Variante auswählen' : 'Choose your variant' }}</h2>
          <button v-for="spec in store.activeBatch?.content.spec_options" :key="spec.key" type="button"
            class="w-full min-h-14 rounded-xl border border-[#EAECF0] bg-white p-3 text-left text-sm"
            @click="store.selectSpec(spec.key)">{{ store.tText(spec.label) }}</button>
          <p class="text-sm text-[#4B5563]">{{ contactSeller(store.lang) }}</p>
        </section>

        <router-view v-else-if="!published || route.name === 'published-tasks'" :key="published ? publishedKey : undefined" />
      </main>

      <!-- Fixed Bottom 4-Tab Navigation Bar (56px + safe-area-inset-bottom, frosted glass surface) -->
      <nav
        v-if="showBottomTabs"
        aria-label="Primary tool navigation"
        class="fixed bottom-0 inset-x-0 z-30 flex justify-center pointer-events-none"
      >
        <div
          class="w-full max-w-[430px] bg-white/92 backdrop-blur-md border-t border-black/[0.06] pb-[env(safe-area-inset-bottom)] pointer-events-auto"
        >
          <div class="h-[56px] grid grid-cols-4">
            <button
              type="button"
              class="flex flex-col items-center justify-center gap-1 transition active:scale-95"
              :class="route.name === 'landing' ? 'text-[#2563EB]' : 'text-[#9CA3AF] hover:text-[#4B5563]'"
              @click="switchTab('landing')"
            >
              <Wrench
                :class="route.name === 'landing' ? 'w-[21px] h-[21px] stroke-[2.25]' : 'w-[19px] h-[19px] stroke-[1.6]'"
              />
              <span
                class="leading-none tracking-tight"
                :class="route.name === 'landing' ? 'text-[10.5px] font-semibold' : 'text-[10px] font-medium'"
              >
                {{ t('tabs.troubleshoot') }}
              </span>
            </button>

            <button
              type="button"
              class="flex flex-col items-center justify-center gap-1 transition active:scale-95"
              :class="route.name === 'ai' ? 'text-[#2563EB]' : 'text-[#9CA3AF] hover:text-[#4B5563]'"
              @click="switchTab('ai')"
            >
              <Sparkles
                :class="route.name === 'ai' ? 'w-[21px] h-[21px] stroke-[2.25]' : 'w-[19px] h-[19px] stroke-[1.6]'"
              />
              <span
                class="leading-none tracking-tight"
                :class="route.name === 'ai' ? 'text-[10.5px] font-semibold' : 'text-[10px] font-medium'"
              >
                {{ t('tabs.ai') }}
              </span>
            </button>

            <button
              type="button"
              class="flex flex-col items-center justify-center gap-1 transition relative active:scale-95"
              :class="route.name === 'parts' ? 'text-[#2563EB]' : 'text-[#9CA3AF] hover:text-[#4B5563]'"
              @click="switchTab('parts')"
            >
              <div class="relative">
                <PackageCheck
                  :class="route.name === 'parts' ? 'w-[21px] h-[21px] stroke-[2.25]' : 'w-[19px] h-[19px] stroke-[1.6]'"
                />
                <span
                  v-if="store.currentClaim && store.currentClaim.status !== 'VERIFIED' && route.name !== 'parts'"
                  class="absolute -top-0.5 -right-1.5 w-2 h-2 rounded-full bg-red-500 ring-2 ring-white"
                />
              </div>
              <span
                class="leading-none tracking-tight"
                :class="route.name === 'parts' ? 'text-[10.5px] font-semibold' : 'text-[10px] font-medium'"
              >
                {{ t('tabs.parts') }}
              </span>
            </button>

            <button
              type="button"
              class="flex flex-col items-center justify-center gap-1 transition active:scale-95"
              :class="route.name === 'service' ? 'text-[#2563EB]' : 'text-[#9CA3AF] hover:text-[#4B5563]'"
              @click="switchTab('service')"
            >
              <ShieldCheck
                :class="route.name === 'service' ? 'w-[21px] h-[21px] stroke-[2.25]' : 'w-[19px] h-[19px] stroke-[1.6]'"
              />
              <span
                class="leading-none tracking-tight"
                :class="route.name === 'service' ? 'text-[10.5px] font-semibold' : 'text-[10px] font-medium'"
              >
                {{ t('tabs.service') }}
              </span>
            </button>
          </div>
        </div>
      </nav>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  AlertTriangle,
  ArrowLeft,
  ChevronDown,
  Cpu,
  Globe,
  PackageCheck,
  ShieldCheck,
  Sparkles,
  Wrench,
} from 'lucide-vue-next'
import { computed, onBeforeUnmount, onMounted, ref, watch, watchEffect } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useGuideStore } from './stores/useGuideStore'
import { contactSeller } from '@shared/task-runner/legacyPresentation'
import { publishedLocation } from './router'
import type { LangCode } from './types/guide'

const route = useRoute()
const router = useRouter()
const store = useGuideStore()
const { t } = useI18n()

const langOpen = ref(false)
const langMenuRef = ref<HTMLElement | null>(null)

const isSystemRoute = computed(() => route.name === 'demo' || route.name === 'magic-confirm')
const published = computed(() => !isSystemRoute.value && (store.product?.read_mode === 'v1' || route.name === 'published-tasks'))
const publishedKey = computed(() => JSON.stringify([route.params.shortCode, route.query.entry, route.query.lang,
  route.query.variant, route.query.pack, route.query.spec, route.query.target]))
const isPrimaryTabRoute = computed(() => {
  const n = String(route.name || '')
  return n === 'landing' || n === 'ai' || n === 'parts' || n === 'service'
})
const showBottomTabs = computed(
  () => !isSystemRoute.value && !published.value && !!store.product && isPrimaryTabRoute.value,
)

const activeCode = computed(() => (route.params.shortCode as string) || '')

const brandInitial = computed(() => {
  const name = store.tText(store.product?.brand_name) || 'AK'
  return name.slice(0, 2).toUpperCase()
})

const shortBrandName = computed(() => {
  const raw = (store.tText(store.product?.brand_name) || '').trim()
  if (!raw) return ''
  if (raw.includes(' ')) {
    return raw.split(/\s+/)[0]
  }
  const stripped = raw.replace(/(?:家用|厨下|户外|智能|科技|官方|旗舰|电气|设备|装备|净水|暖风).*$/, '')
  const candidate = stripped.length >= 2 ? stripped : raw
  return candidate.length > 4 ? candidate.slice(0, 4) : candidate
})

const shortHeaderTitle = computed(() => {
  if (!store.product) return ''
  const brand = shortBrandName.value
  const model = store.product.model_code
  return brand && model ? `${brand} · ${model}` : model || brand
})

const subpageLabel = computed(() => {
  const l = store.lang
  const rn = String(route.name || '')
  if (rn === 'unboxing') return l === 'zh' ? '新机开箱安装' : l === 'de' ? 'Teile-Check' : 'Setup Check'
  if (rn === 'steps') {
    const sc = String(route.params.scene || '')
    if (sc === 'daily_operation') return l === 'zh' ? '日常操作与保养' : l === 'de' ? 'Bedienung und Pflege' : 'Use and care'
    if (sc === 'fault_diagnosis') return l === 'zh' ? '故障排查' : l === 'de' ? 'Fehlerhilfe' : 'Troubleshoot'
    return l === 'zh' ? '新机开箱安装' : l === 'de' ? 'Aufbau' : 'Guided Setup'
  }
  if (rn === 'faults') {
    if (route.query.fault) return l === 'zh' ? '故障快查' : l === 'de' ? 'Fehlerhilfe' : 'Fault Guide'
    return l === 'zh' ? '全部排障' : l === 'de' ? 'Alle Hilfen' : 'All Checks'
  }
  if (rn === 'voucher') return l === 'zh' ? '核销凭证' : l === 'de' ? 'Service-Beleg' : 'Support Ticket'
  return shortHeaderTitle.value
})

const availableLangs = computed<LangCode[]>(() => {
  const langs = store.activeBatch?.content.supported_langs
  return langs && langs.length ? langs : ['zh', 'en']
})

function langLabel(l: LangCode) {
  if (l === 'zh') return '中'
  return l.toUpperCase()
}

function langFullName(l: LangCode) {
  if (l === 'zh') return '中文'
  if (l === 'de') return 'Deutsch'
  return 'English'
}

function selectLang(l: LangCode) {
  store.setLanguage(l)
  langOpen.value = false
}

function onDocClick(e: MouseEvent) {
  if (!langOpen.value) return
  if (langMenuRef.value && !langMenuRef.value.contains(e.target as Node)) {
    langOpen.value = false
  }
}

onMounted(() => document.addEventListener('click', onDocClick))
onBeforeUnmount(() => document.removeEventListener('click', onDocClick))

function chooseBatch(id: string) {
  store.selectBatch(id)
  const query = { ...route.query, batch: store.activeBatch?.batch_code }
  router.replace({ path: route.path, query })
}

function preservedContextQuery() {
  if (!published.value) return store.guideQuery(route.query)
  const q: Record<string, string> = {}
  for (const key of ['entry', 'lang', 'batch', 'variant', 'pack', 'spec']) {
    const value = route.query[key]
    if (typeof value === 'string') q[key] = value
  }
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

function goBackFromSubpage() {
  if (
    typeof window !== 'undefined' &&
    typeof window.history.state?.back === 'string' &&
    window.history.state.back.startsWith('/s/')
  ) {
    router.back()
    return
  }
  goProductHome()
}

watch(
  () => route.name,
  (n) => {
    if (n !== 'steps') {
      store.subpageRightText = ''
    }
  },
  { immediate: true },
)

function switchTab(target: 'landing' | 'ai' | 'parts' | 'service') {
  if (!store.product) return
  const base = `/s/${store.product.short_code}`
  const path = target === 'landing' ? base : `${base}/${target}`
  router.push({ path, query: preservedContextQuery() })
}

const lastLoadedKey = ref('')
const routeContext = computed(() => JSON.stringify([
  activeCode.value, route.query.entry, route.query.lang, route.query.preview,
]))
async function reloadCurrentProduct() {
  const code = activeCode.value
  if (!code || isSystemRoute.value) return
  const key = routeContext.value
  if (lastLoadedKey.value !== key) {
    store.product = null
    lastLoadedKey.value = key
  }
  const lang = route.query.lang
  await store.initProduct(code, {
    lang: lang === 'zh' || lang === 'en' || lang === 'de' ? lang : undefined,
    batch: typeof route.query.batch === 'string' ? route.query.batch : undefined,
    entry: typeof route.query.entry === 'string' ? route.query.entry : undefined,
    demo: route.query.demo === '1',
    preview: route.query.preview === '1',
  })
  if (key === routeContext.value && store.product?.read_mode === 'v1' && route.name !== 'published-tasks') {
    await router.replace(publishedLocation(route))
  }
}

watch(
  [routeContext, () => route.name, () => route.query.batch, () => route.query.demo],
  async ([key]) => {
    if (isSystemRoute.value || !activeCode.value) return
    if (!store.product || lastLoadedKey.value !== key) {
      await reloadCurrentProduct()
      return
    }
    if (store.product.read_mode === 'v1') {
      if (route.name !== 'published-tasks') await router.replace(publishedLocation(route))
      return
    }
    if (route.query.demo === '1') store.demoFixturesEnabled = true
    const batch = route.query.batch
    if (typeof batch === 'string') {
      const matched = store.product.batches.find(b => b.batch_code.toLowerCase() === batch.trim().toLowerCase())
      if (!matched) store.batchPending = true
      else if (store.batchPending || matched.guide_id !== store.activeGuideId) store.selectBatch(matched.guide_id)
    }
  },
  { immediate: true },
)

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
