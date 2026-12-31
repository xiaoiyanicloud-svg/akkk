<template>
  <n-config-provider
    :theme-overrides="themeOverrides"
    :locale="loc.isEn ? enUS : zhCN"
    :date-locale="loc.isEn ? dateEnUS : dateZhCN"
  >
    <n-message-provider placement="top-right" :container-style="{ top: '68px', right: '20px' }">
      <router-view v-if="route.meta.public" />

      <div
        v-else-if="auth.isAuthenticated"
        :key="[auth.merchant?.id, auth.user?.id, auth.user?.role].join('/')"
        class="h-dvh w-full flex overflow-hidden bg-[var(--ak-surface-canvas)] text-[#111827]"
      >
        <div class="flex-1 min-w-0 h-full flex flex-col overflow-hidden">
          <header class="mast">
            <div class="brand">
              <svg width="27" height="27" viewBox="0 0 27 27" aria-hidden="true">
                <rect width="27" height="27" rx="7" fill="#111827" />
                <path d="M6 8h15M6 14h10M11 20h10" stroke="white" stroke-width="2" />
                <circle cx="20" cy="14" r="1.7" fill="#60a5fa" />
              </svg>
              {{ loc.bi('一物一灵', 'AKKK') }}
            </div>
            <nav v-if="auth.isOwner && !isNarrowMobile" class="tabs" :aria-label="loc.bi('主导航', 'Main navigation')">
              <router-link
                v-for="item in navItems"
                :key="item.to"
                :to="item.to"
                :class="{ 'ak-nav-active': isNavActive(item) }"
              >{{ item.label }}</router-link>
            </nav>
            <nav v-if="!auth.isOwner" id="service-nav" class="tabs" :aria-label="loc.bi('客服工作区', 'Support workspace')" />
            <div class="mast-right">
              <button
                type="button"
                class="lang-pill"
                :aria-label="loc.bi('Switch to English', '切换中文')"
                @click="loc.toggleLocale()"
              >
                {{ loc.isEn ? '中' : 'EN' }}
              </button>
              <button class="identity" :aria-label="loc.bi('账号与快捷菜单', 'Account menu')" @click="showMobileAccountSheet = true">
                <span>{{ auth.merchant?.name }}</span>
                <strong>{{ userInitial }}</strong>
              </button>
            </div>
          </header>
          <nav v-if="auth.isOwner && route.name === 'claims'" id="service-nav" class="tabs secondary" :aria-label="loc.bi('客服工作区', 'Support workspace')" />
          <div id="ak-context-actions" class="context-actions" />

          <!-- Main Viewport -->
          <main
            v-if="isFullBleedRoute"
            class="flex-1 min-h-0 w-full flex flex-col overflow-hidden"
            :class="showMobileBottomNav ? 'pb-[calc(54px+env(safe-area-inset-bottom))] min-[600px]:pb-0' : ''"
          >
            <router-view />
          </main>
          <main
            v-else
            class="flex-1 min-h-0 w-full overflow-y-auto"
            :class="isNarrowMobile ? 'ak-no-scrollbar' : 'ak-scroll'"
          >
            <div
              class="w-full mx-auto px-3 min-[600px]:px-5 sm:px-6 py-3 min-[600px]:py-5"
              :class="[route.name !== 'dashboard' && 'max-w-[1160px]', showMobileBottomNav ? 'pb-[calc(68px+env(safe-area-inset-bottom))] min-[600px]:pb-5' : 'pb-[max(1.25rem,env(safe-area-inset-bottom))] min-[600px]:pb-5']"
            >
              <router-view />
            </div>
          </main>
        </div>

        <!-- Mobile Fixed 4-Tab Bottom Nav (Owner only, < 600px) -->
        <nav
          v-if="showMobileBottomNav"
          aria-label="移动端主导航"
          class="min-[600px]:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 backdrop-blur-md border-t border-[#ECEEF2] pb-[env(safe-area-inset-bottom)] select-none"
        >
          <div class="grid grid-cols-4 h-[54px]">
            <router-link
              v-for="item in navItems"
              :key="item.to"
              :to="item.to"
              class="flex flex-col items-center justify-center gap-0.5 transition-colors no-underline focus:outline-none"
              :class="
                isNavActive(item)
                  ? 'text-[#111827]'
                  : 'text-[#86909C]'
              "
            >
              <component
                :is="item.icon"
                class="w-[20px] h-[20px] shrink-0"
                :stroke-width="isNavActive(item) ? 2.2 : 1.6"
              />
              <span
                class="text-[10px] leading-tight"
                :class="isNavActive(item) ? 'font-semibold' : 'font-medium'"
              >
                {{ item.mobileLabel }}
              </span>
            </router-link>
          </div>
        </nav>

        <!-- Mobile Account Action Bottom Sheet (< 600px) -->
        <div
          v-if="showMobileAccountSheet"
          role="dialog"
          aria-modal="true"
          class="fixed inset-0 z-50 bg-black/35 flex items-end justify-center min-[600px]:items-start min-[600px]:justify-end min-[600px]:p-4"
          @click.self="showMobileAccountSheet = false"
        >
          <div class="w-full max-w-sm bg-white min-[600px]:rounded-xl rounded-t-[16px] border-t border-[#E5E7EB] shadow-2xl overflow-hidden pb-[max(1rem,env(safe-area-inset-bottom))]">
            <div class="flex justify-center pt-2.5 pb-1">
              <span class="w-9 h-1 rounded-full bg-[#D1D5DB]" />
            </div>
            <div class="px-4 py-3 border-b border-[#E5E7EB] flex items-center justify-between gap-3">
              <div class="flex items-center gap-2.5 min-w-0">
                <div
                  class="w-9 h-9 rounded-full bg-[#F3F4F6] border border-[#E5E7EB] text-xs font-semibold text-[#111827] flex items-center justify-center shrink-0"
                >
                  {{ userInitial }}
                </div>
                <div class="min-w-0">
                  <div class="text-sm font-semibold text-[#111827] truncate">
                    {{ auth.merchant?.name || loc.bi('商家工作台', 'Merchant Workbench') }}
                  </div>
                  <div class="text-xs text-[#6B7280] truncate">
                    {{ auth.user?.username || loc.bi('账号', 'Account') }} · {{ auth.isOwner ? loc.bi('老板 · 全部权限', 'Owner · Full Access') : loc.bi('客服 · 接待与核销', 'Support · Claims & Chat') }}
                  </div>
                </div>
              </div>
              <button
                type="button"
                :aria-label="loc.bi('关闭菜单', 'Close menu')"
                class="w-10 h-10 -mr-1 rounded-lg text-[#6B7280] hover:text-[#111827] flex items-center justify-center cursor-pointer"
                @click="showMobileAccountSheet = false"
              >
                <X class="w-4 h-4" />
              </button>
            </div>

            <div class="p-2 divide-y divide-[#F3F4F6]">
              <router-link v-if="auth.isOwner" to="/guides"
                class="min-h-[48px] px-3 rounded-[8px] flex items-center gap-3 text-sm font-medium text-[#2563EB] active:bg-[#EFF6FF] no-underline"
                @click="showMobileAccountSheet = false"
              >
                <ExternalLink class="w-4 h-4 shrink-0" />
                <span>{{ loc.bi('选产品查看买家指南', 'View Buyer Guides') }}</span>
              </router-link>

              <button
                type="button"
                class="w-full min-h-[48px] px-3 rounded-[8px] flex items-center gap-3 text-sm font-medium text-[#111827] active:bg-[#F3F4F6] text-left cursor-pointer"
                @click="openTeamModalFromMobileSheet"
              >
                <Settings class="w-4 h-4 shrink-0 text-[#6B7280]" />
                <span>{{ auth.isOwner ? loc.bi('团队客服与改密', 'Team & Password') : loc.bi('修改个人登录密码', 'Change Password') }}</span>
              </button>

              <button
                type="button"
                class="w-full min-h-[48px] px-3 rounded-[8px] flex items-center gap-3 text-sm font-medium text-[#B91C1C] active:bg-[#FEF2F2] text-left cursor-pointer"
                @click="handleMobileLogout"
              >
                <LogOut class="w-4 h-4 shrink-0" />
                <span>{{ loc.bi('退出登录', 'Sign Out') }}</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      <TeamSettingsModal v-model:show="showTeamModal" />
    </n-message-provider>
  </n-config-provider>
</template>

<script setup lang="ts">
import {
  BarChart3,
  ClipboardCheck,
  ExternalLink,
  Layers,
  LogOut,
  QrCode,
  Settings,
  X,
} from 'lucide-vue-next'
import { dateEnUS, dateZhCN, enUS, NConfigProvider, NMessageProvider, zhCN, type GlobalThemeOverrides } from 'naive-ui'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeamSettingsModal from './components/TeamSettingsModal.vue'
import { STORAGE_KEY, useAuthStore } from './stores/useAuthStore'
import { useLocaleStore } from './stores/useLocaleStore'

const showTeamModal = ref(false)
const showMobileAccountSheet = ref(false)

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const loc = useLocaleStore()

const isFullBleedRoute = computed(() => String(route.name || '').startsWith('guide') || route.name === 'claims')
const showMobileBottomNav = computed(() => auth.isOwner)

const navItems = computed(() => [
  { to: '/guides', name: 'guides', label: loc.bi('产品指南', 'Product Guides'), mobileLabel: loc.bi('指南', 'Guides'), icon: Layers },
  { to: '/', name: 'claims', label: loc.bi('客服核销台', 'Support Desk'), mobileLabel: loc.bi('核销', 'Claims'), icon: ClipboardCheck },
  { to: '/dashboard', name: 'dashboard', label: loc.bi('省钱看板', 'Savings Ledger'), mobileLabel: loc.bi('看板', 'Savings'), icon: BarChart3 },
  { to: '/stickers', name: 'stickers', label: loc.bi('贴纸部署', 'Stickers & Backup'), mobileLabel: loc.bi('部署', 'Stickers'), icon: QrCode },
])

function isNavActive(item: { to: string; name: string }) {
  if (item.to === '/') return route.path === '/'
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

const userInitial = computed(() => (auth.user?.username || 'A').trim().charAt(0).toUpperCase() || 'A')

const isNarrowMobile = ref(typeof window !== 'undefined' ? window.innerWidth < 600 : false)
let mobileMediaQuery: MediaQueryList | null = null

function handleMobileMediaChange(event: MediaQueryListEvent) {
  isNarrowMobile.value = event.matches
}

function onAppKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && showMobileAccountSheet.value) {
    showMobileAccountSheet.value = false
  }
}

watch(
  () => route.fullPath,
  () => {
    showMobileAccountSheet.value = false
  },
)

function accountChanged(event:StorageEvent){
  if(event.storageArea!==localStorage||event.key!==STORAGE_KEY&&event.key!==null)return
  let current
  try{current=JSON.parse(localStorage.getItem(STORAGE_KEY)||'null')}catch{current=null}
  if(current?.token===auth.token&&current?.user?.id===auth.user?.id&&current?.user?.role===auth.user?.role
    &&current?.merchant?.id===auth.merchant?.id)return
  // 另一标签页进入了新的账号，立即卸载旧界面。不要清除新账号的持久化会话。
  auth.dropSession()
  void nextTick(()=>window.location.replace('/login'))
}
onMounted(() => {
  if (typeof window === 'undefined') return
  window.addEventListener('storage', accountChanged)
  window.addEventListener('keydown', onAppKeydown)
  if (!window.matchMedia) return
  mobileMediaQuery = window.matchMedia('(max-width: 599px)')
  isNarrowMobile.value = mobileMediaQuery.matches
  mobileMediaQuery.addEventListener('change', handleMobileMediaChange)
})

onBeforeUnmount(() => {
  if (typeof window !== 'undefined') {
    window.removeEventListener('keydown', onAppKeydown)
    window.removeEventListener('storage', accountChanged)
  }
  mobileMediaQuery?.removeEventListener('change', handleMobileMediaChange)
})

const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#111827',
    primaryColorHover: '#1f2937',
    primaryColorPressed: '#030712',
    infoColor: '#2563EB',
    borderRadius: '8px',
  },
  Tooltip: {
    color: '#111827',
    textColor: '#FFFFFF',
    borderRadius: '6px',
    padding: '4px 8px',
    fontSize: '12px',
  },
}

function openTeamModalFromMobileSheet() {
  showMobileAccountSheet.value = false
  showTeamModal.value = true
}

async function handleMobileLogout() {
  showMobileAccountSheet.value = false
  await onLogout()
}

async function onLogout() {
  const failure = await router.replace({ name: 'login', query: { logout: '1' } })
  if (!failure) {
    auth.clearAuth()
  }
}
</script>
<style scoped>
.mast, .tabs, .identity, .brand, .context-actions {
  display:flex; align-items:center; flex-shrink:0; background:white; color:#111827;
}
.mast {
  min-height:58px; justify-content:space-between; gap:12px; padding:0 22px;
  border-bottom:1px solid #eaecf0; padding-top:env(safe-area-inset-top);
}
.brand { gap:8px; font-size:17px; font-weight:680; letter-spacing:1px; white-space:nowrap; flex-shrink:0; }
.mast-right { display:flex; align-items:center; gap:8px; flex-shrink:0; min-width:0; }
.lang-pill { height:28px; min-width:32px; padding:0 9px; border-radius:999px; border:1px solid #e5e7eb; background:#f8fafc; color:#374151; font-size:12px; font-weight:600; cursor:pointer; flex-shrink:0; display:inline-flex; align-items:center; justify-content:center; }
.lang-pill:hover { border-color:#cbd5e1; color:#111827; }
.identity { gap:8px; font-size:12px; color:#475569; cursor:pointer; min-width:0; }
.identity span { max-width:14vw; overflow:hidden; white-space:nowrap; text-overflow:ellipsis; }
.identity strong { display:grid; place-items:center; width:28px; height:28px; border-radius:50%; background:#f5f6f8; }
.tabs { gap:24px; font-size:13px; }
.tabs a, .tabs :deep(button) { padding:16px 0 14px; border-bottom:2px solid transparent; color:#475569; cursor:pointer; }
.tabs a:hover, .tabs :deep(button:hover) { color:#2563eb; }
.tabs a.ak-nav-active,.tabs a.router-link-exact-active,.tabs :deep([aria-pressed="true"]) { border-color:#2563eb; font-weight:650; color:#111827; }
.secondary,.context-actions { padding:0 22px; border-bottom:1px solid #eaecf0; }
.context-actions { justify-content:flex-end; min-height:44px; gap:8px; }
.context-actions:not(:has(> *)), .tabs:empty { display:none; }
@media(max-width:720px) {
  .mast { padding:11px 15px 0; flex-wrap:wrap; gap:0 12px; }
  .mast:has(.tabs) .tabs { width:100%; order:3; gap:18px; }
  .mast:not(:has(.tabs)) { padding-bottom:10px; }
  .tabs a,.tabs :deep(button) { padding:10px 0 8px; }
  .identity span { max-width:26vw; }
  .context-actions { padding:5px 12px; flex-wrap:wrap; }
}
</style>
