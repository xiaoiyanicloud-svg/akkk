<template>
  <n-config-provider :theme-overrides="themeOverrides">
    <n-message-provider>
      <router-view v-if="route.meta.public" />

      <div
        v-else
        class="h-dvh w-full flex overflow-hidden bg-[var(--ak-surface-canvas)] text-[#111827]"
      >
        <!-- Left Fixed App Shell Sidebar -->
        <aside
          class="hidden min-[600px]:flex h-full shrink-0 w-[60px] lg:w-[216px] bg-white border-r border-[#E5E7EB] flex-col select-none"
        >
          <!-- 1. Top: Brand Logo + Merchant Name -->
          <div
            class="h-[52px] shrink-0 border-b border-[#E5E7EB] px-2 lg:px-3.5 flex items-center justify-center lg:justify-start"
          >
            <n-tooltip placement="right" :disabled="isDesktop" :delay="120">
              <template #trigger>
                <div class="flex items-center justify-center lg:justify-start gap-2.5 min-w-0 w-full">
                  <div
                    class="w-7 h-7 rounded-[7px] bg-[#111827] text-white font-mono font-bold text-[11px] flex items-center justify-center shrink-0"
                  >
                    AK
                  </div>
                  <span class="hidden lg:block text-[13px] font-semibold text-[#111827] truncate">
                    {{ auth.merchant?.name || '商家工作台' }}
                  </span>
                </div>
              </template>
              {{ auth.merchant?.name || '商家工作台' }}
            </n-tooltip>
          </div>

          <!-- 2. Middle: Role-Scoped Primary Navigation -->
          <nav
            class="flex-1 min-h-0 overflow-y-auto ak-scroll py-2.5 px-2 space-y-0.5"
            aria-label="主导航"
          >
            <n-tooltip
              v-for="item in navItems"
              :key="item.to"
              placement="right"
              :disabled="isDesktop"
              :delay="120"
            >
              <template #trigger>
                <router-link
                  :to="item.to"
                  class="group relative flex items-center justify-center lg:justify-start gap-2.5 h-9 px-0 lg:px-2.5 rounded-[8px] text-[13px] transition-colors"
                  :class="
                    route.path === item.to
                      ? 'bg-[#F3F4F6] text-[#111827] font-semibold'
                      : 'text-[#6B7280] font-medium hover:text-[#111827] hover:bg-[#F9FAFB]'
                  "
                >
                  <span
                    v-if="route.path === item.to"
                    class="absolute left-0 top-1.5 bottom-1.5 w-[2px] rounded-r bg-[#111827]"
                  />
                  <component :is="item.icon" class="w-4 h-4 shrink-0" />
                  <span class="hidden lg:inline truncate">{{ item.label }}</span>
                </router-link>
              </template>
              {{ item.label }}
            </n-tooltip>
          </nav>

          <!-- 3. Bottom: H5 Preview + Account Role + Logout -->
          <div class="shrink-0 border-t border-[#E5E7EB] p-2 space-y-1">
            <n-tooltip placement="right" :disabled="isDesktop" :delay="120">
              <template #trigger>
                <a
                  :href="`${h5BaseUrl}/demo?preview=1`"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="flex items-center justify-center lg:justify-start gap-2.5 h-8.5 px-0 lg:px-2.5 rounded-[8px] text-xs font-medium text-[#2563EB] hover:bg-[#EFF6FF] transition-colors"
                >
                  <ExternalLink class="w-4 h-4 shrink-0" />
                  <span class="hidden lg:inline truncate">预览用户扫码端</span>
                </a>
              </template>
              预览用户扫码端
            </n-tooltip>

            <div
              class="pt-1.5 mt-1 border-t border-[#F3F4F6] flex flex-col lg:flex-row items-center lg:justify-between gap-1 lg:px-1.5"
            >
              <n-tooltip placement="right" :disabled="isDesktop" :delay="120">
                <template #trigger>
                  <div class="flex items-center gap-2 min-w-0 py-1 cursor-default">
                    <div
                      class="w-6 h-6 rounded-[6px] bg-[#F3F4F6] border border-[#E5E7EB] text-[11px] font-semibold text-[#111827] flex items-center justify-center shrink-0"
                    >
                      {{ userInitial }}
                    </div>
                    <div class="hidden lg:block min-w-0 leading-tight">
                      <div class="text-[12px] font-medium text-[#111827] truncate">
                        {{ auth.user?.username || '账号' }}
                      </div>
                      <div class="text-[11px] text-[#6B7280] truncate">
                        {{ auth.isOwner ? '老板' : '客服' }}
                      </div>
                    </div>
                  </div>
                </template>
                {{ `${auth.user?.username || '账号'} · ${auth.isOwner ? '老板' : '客服'}` }}
              </n-tooltip>

              <div class="flex flex-col lg:flex-row items-center gap-1 lg:gap-0.5 shrink-0">
                <n-tooltip placement="right" :disabled="isDesktop" :delay="120">
                  <template #trigger>
                    <button
                      type="button"
                      aria-label="账号与团队设置"
                      class="w-8 h-8 lg:w-7 lg:h-7 rounded-[7px] text-[#6B7280] hover:text-[#111827] hover:bg-[#F3F4F6] flex items-center justify-center transition-colors cursor-pointer shrink-0"
                      @click="showTeamModal = true"
                    >
                      <Settings class="w-3.5 h-3.5" />
                    </button>
                  </template>
                  账号与团队设置
                </n-tooltip>

                <n-tooltip placement="right" :disabled="isDesktop" :delay="120">
                  <template #trigger>
                    <button
                      type="button"
                      @click="onLogout"
                      aria-label="退出登录"
                      class="w-8 h-8 lg:w-7 lg:h-7 rounded-[7px] text-[#6B7280] hover:text-[#111827] hover:bg-[#F3F4F6] flex items-center justify-center transition-colors cursor-pointer shrink-0"
                    >
                      <LogOut class="w-3.5 h-3.5" />
                    </button>
                  </template>
                  退出登录
                </n-tooltip>
              </div>
            </div>
          </div>
        </aside>

        <!-- Right Content Column -->
        <div class="flex-1 min-w-0 h-full flex flex-col overflow-hidden bg-[var(--ak-surface-canvas)]">
          <!-- Unified Context Bar (GuideBuilderForm supplies its own 52px context bar) -->
          <header
            v-if="!isWorkbenchRoute"
            class="shrink-0 bg-white border-b border-[#ECEEF2] pt-[env(safe-area-inset-top)] min-[600px]:pt-0"
          >
            <div class="h-12 min-[600px]:h-[52px] px-3.5 min-[600px]:px-4 sm:px-6 flex items-center justify-between gap-2 min-[600px]:gap-3">
              <div class="flex items-center gap-2 min-w-0">
                <div
                  class="flex min-[600px]:hidden w-7 h-7 rounded-[7px] bg-[#111827] text-white font-bold text-[11px] items-center justify-center shrink-0"
                >
                  AK
                </div>
                <h1 class="text-[15px] min-[600px]:text-[14px] font-semibold text-[#1D2129] tracking-[-0.01em] truncate m-0">
                  {{ currentPageTitle }}
                </h1>
              </div>
              <div class="flex items-center gap-1.5 min-[600px]:gap-2 shrink-0 min-w-0">
                <div id="ak-context-actions" class="flex items-center gap-1.5 min-[600px]:gap-2 shrink-0 min-w-0" />
                <button
                  type="button"
                  aria-label="账号与快捷菜单"
                  class="min-[600px]:hidden w-10 h-10 -mr-1.5 flex items-center justify-center shrink-0 cursor-pointer"
                  @click="showMobileAccountSheet = true"
                >
                  <span
                    class="w-7.5 h-7.5 rounded-full bg-[#F4F5F7] border border-[#ECEEF2] text-[12px] font-semibold text-[#1D2129] flex items-center justify-center"
                  >
                    {{ userInitial }}
                  </span>
                </button>
              </div>
            </div>
          </header>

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
              class="w-full max-w-[1160px] mx-auto px-3 min-[600px]:px-5 sm:px-6 py-3 min-[600px]:py-5"
              :class="showMobileBottomNav ? 'pb-[calc(68px+env(safe-area-inset-bottom))] min-[600px]:pb-5' : 'pb-[max(1.25rem,env(safe-area-inset-bottom))] min-[600px]:pb-5'"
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
                route.path === item.to
                  ? 'text-[#111827]'
                  : 'text-[#86909C]'
              "
            >
              <component
                :is="item.icon"
                class="w-[20px] h-[20px] shrink-0"
                :stroke-width="route.path === item.to ? 2.2 : 1.6"
              />
              <span
                class="text-[10px] leading-tight"
                :class="route.path === item.to ? 'font-semibold' : 'font-medium'"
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
          class="fixed inset-0 z-50 bg-black/45 flex items-end justify-center min-[600px]:hidden"
          @click.self="showMobileAccountSheet = false"
        >
          <div class="w-full bg-white rounded-t-[16px] border-t border-[#E5E7EB] shadow-2xl overflow-hidden pb-[max(1rem,env(safe-area-inset-bottom))]">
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
                    {{ auth.merchant?.name || '商家工作台' }}
                  </div>
                  <div class="text-xs text-[#6B7280] truncate">
                    {{ auth.user?.username || '账号' }} · {{ auth.isOwner ? '老板 · 全部权限' : '客服 · 仅核销台' }}
                  </div>
                </div>
              </div>
              <button
                type="button"
                aria-label="关闭菜单"
                class="w-10 h-10 -mr-1 rounded-lg text-[#6B7280] hover:text-[#111827] flex items-center justify-center cursor-pointer"
                @click="showMobileAccountSheet = false"
              >
                <X class="w-4 h-4" />
              </button>
            </div>

            <div class="p-2 divide-y divide-[#F3F4F6]">
              <a
                :href="`${h5BaseUrl}/demo?preview=1`"
                target="_blank"
                rel="noopener noreferrer"
                class="min-h-[48px] px-3 rounded-[8px] flex items-center gap-3 text-sm font-medium text-[#2563EB] active:bg-[#EFF6FF] no-underline"
                @click="showMobileAccountSheet = false"
              >
                <ExternalLink class="w-4 h-4 shrink-0" />
                <span>预览用户扫码端</span>
              </a>

              <button
                type="button"
                class="w-full min-h-[48px] px-3 rounded-[8px] flex items-center gap-3 text-sm font-medium text-[#111827] active:bg-[#F3F4F6] text-left cursor-pointer"
                @click="openTeamModalFromMobileSheet"
              >
                <Settings class="w-4 h-4 shrink-0 text-[#6B7280]" />
                <span>{{ auth.isOwner ? '团队客服与改密' : '修改个人登录密码' }}</span>
              </button>

              <button
                type="button"
                class="w-full min-h-[48px] px-3 rounded-[8px] flex items-center gap-3 text-sm font-medium text-[#B91C1C] active:bg-[#FEF2F2] text-left cursor-pointer"
                @click="handleMobileLogout"
              >
                <LogOut class="w-4 h-4 shrink-0" />
                <span>退出登录</span>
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
import { NConfigProvider, NMessageProvider, NTooltip, type GlobalThemeOverrides } from 'naive-ui'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeamSettingsModal from './components/TeamSettingsModal.vue'
import { useAuthStore } from './stores/useAuthStore'

const showTeamModal = ref(false)
const showMobileAccountSheet = ref(false)

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const isWorkbenchRoute = computed(() => route.name === 'guides')
const isFullBleedRoute = computed(() => route.name === 'guides' || route.name === 'claims')
const showMobileBottomNav = computed(() => auth.isOwner)
const h5BaseUrl = (import.meta.env.VITE_H5_BASE_URL || 'http://localhost:5173').replace(/\/+$/, '')

const navItems = computed(() => {
  const items = [
    { to: '/', name: 'claims', label: '客服核销台', mobileLabel: '核销', icon: ClipboardCheck },
  ]
  if (auth.isOwner) {
    items.push(
      { to: '/dashboard', name: 'dashboard', label: '省钱看板', mobileLabel: '看板', icon: BarChart3 },
      { to: '/guides', name: 'guides', label: '机型编排', mobileLabel: '编排', icon: Layers },
      { to: '/stickers', name: 'stickers', label: '贴纸部署', mobileLabel: '部署', icon: QrCode },
    )
  }
  return items
})

const pageTitleMap: Record<string, string> = {
  claims: '客服核销台',
  dashboard: '省钱看板',
  guides: '机型编排',
  stickers: '贴纸部署',
}

const currentPageTitle = computed(() => pageTitleMap[String(route.name || '')] || '商家工作台')
const userInitial = computed(() => (auth.user?.username || 'A').trim().charAt(0).toUpperCase() || 'A')

const isDesktop = ref(typeof window !== 'undefined' ? window.innerWidth >= 1024 : true)
const isNarrowMobile = ref(typeof window !== 'undefined' ? window.innerWidth < 600 : false)
let mediaQuery: MediaQueryList | null = null
let mobileMediaQuery: MediaQueryList | null = null

function handleMediaChange(event: MediaQueryListEvent) {
  isDesktop.value = event.matches
}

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

onMounted(() => {
  if (typeof window === 'undefined') return
  window.addEventListener('keydown', onAppKeydown)
  if (!window.matchMedia) return
  mediaQuery = window.matchMedia('(min-width: 1024px)')
  isDesktop.value = mediaQuery.matches
  mediaQuery.addEventListener('change', handleMediaChange)
  mobileMediaQuery = window.matchMedia('(max-width: 599px)')
  isNarrowMobile.value = mobileMediaQuery.matches
  mobileMediaQuery.addEventListener('change', handleMobileMediaChange)
})

onBeforeUnmount(() => {
  if (typeof window !== 'undefined') {
    window.removeEventListener('keydown', onAppKeydown)
  }
  mediaQuery?.removeEventListener('change', handleMediaChange)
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
