<template>
  <n-config-provider :theme-overrides="themeOverrides">
    <n-message-provider>
      <router-view v-if="route.meta.public" />

      <div v-else class="min-h-screen flex bg-[#f5f5f4] text-zinc-900">
        <!-- Enterprise Left Sidebar -->
        <aside class="w-60 bg-zinc-950 text-zinc-100 flex flex-col shrink-0 border-r border-zinc-800">
          <div class="px-5 py-4 border-b border-zinc-800/80 flex items-center gap-2.5">
            <div class="w-8 h-8 rounded-lg bg-amber-500 text-zinc-950 font-mono font-black text-xs flex items-center justify-center">
              AK
            </div>
            <div class="min-w-0">
              <div class="text-sm font-bold tracking-tight truncate">AKKK Merchant</div>
              <div class="text-[11px] font-mono text-zinc-400 truncate">{{ auth.planTier || 'PILOT' }}</div>
            </div>
          </div>

          <nav class="flex-1 p-3 space-y-1">
            <router-link
              v-for="item in navItems"
              :key="item.to"
              :to="item.to"
              class="flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs font-semibold transition"
              :class="
                route.path === item.to
                  ? 'bg-white/10 text-white border border-white/10'
                  : 'text-zinc-400 hover:text-zinc-100 hover:bg-white/5'
              "
            >
              <component :is="item.icon" class="w-4 h-4 shrink-0" />
              <span>{{ item.label }}</span>
            </router-link>
          </nav>

          <div class="p-3 border-t border-zinc-800/80 space-y-1.5">
            <a
              href="http://localhost:5173/demo"
              target="_blank"
              class="flex items-center justify-between px-3 py-2 rounded-lg text-[11px] text-zinc-400 hover:text-white hover:bg-white/5"
            >
              <span>C 端样板站 (:5173)</span>
              <ExternalLink class="w-3.5 h-3.5" />
            </a>
            <a
              href="http://127.0.0.1:8000/sys-admin"
              target="_blank"
              class="flex items-center justify-between px-3 py-2 rounded-lg text-[11px] text-zinc-400 hover:text-white hover:bg-white/5"
            >
              <span>SQLAdmin 超管台</span>
              <ExternalLink class="w-3.5 h-3.5" />
            </a>
          </div>
        </aside>

        <!-- Main Workspace -->
        <div class="flex-1 flex flex-col min-w-0">
          <header class="h-14 bg-white border-b border-stone-200 px-6 flex items-center justify-between gap-4 shrink-0">
            <div class="flex items-center gap-2.5 min-w-0">
              <span class="text-sm font-bold text-zinc-900 truncate">{{ auth.tenantName }}</span>
              <n-tag size="small" type="info" :bordered="false">
                {{ auth.regionProfile === 'global' ? '出海跨境线' : '国内实业线' }}
              </n-tag>
            </div>
            <div class="flex items-center gap-3">
              <n-button size="small" secondary @click="onLogout">
                <template #icon><LogOut class="w-3.5 h-3.5" /></template>
                退出登录
              </n-button>
            </div>
          </header>

          <main class="flex-1 p-6 overflow-y-auto">
            <router-view />
          </main>
        </div>
      </div>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup lang="ts">
import { BarChart3, CheckSquare, ExternalLink, Layers, LogOut, QrCode } from 'lucide-vue-next'
import { NButton, NConfigProvider, NMessageProvider, NTag, type GlobalThemeOverrides } from 'naive-ui'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from './stores/useAuthStore'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const navItems = [
  { to: '/', label: '老板省钱账本 & 漏斗', icon: BarChart3 },
  { to: '/vouchers', label: 'PC 客服 4 位口令核销台', icon: CheckSquare },
  { to: '/guides', label: '机型图纸 & 热区步骤编排', icon: Layers },
  { to: '/stickers', label: '印刷贴纸 & 离线逃生包', icon: QrCode },
]

const themeOverrides: GlobalThemeOverrides = {
  common: {
    primaryColor: '#18181b',
    primaryColorHover: '#27272a',
    primaryColorPressed: '#09090b',
    borderRadius: '10px',
  },
}

function onLogout() {
  auth.clearAuth()
  router.push('/login')
}
</script>
