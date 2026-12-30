<template>
  <footer class="pt-5 pb-7 px-3 text-center text-[11px] text-slate-400 leading-relaxed space-y-2">
    <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-200/60 text-slate-500 text-[10px] font-medium">
      <ShieldCheck class="w-3 h-3 text-emerald-600 shrink-0" />
      <span>
        {{
          store.lang === 'zh'
            ? '产品指南与售后支持'
            : store.lang === 'de'
              ? 'Produktanleitung und Kundendienst'
              : 'Product guide and support'
        }}
      </span>
    </div>
    <p class="max-w-[360px] mx-auto">{{ legalLine }}</p>
    <!-- Strictly hidden for retail buyers; shown only in explicit ?demo=1 or ?preview=1 mode -->
    <div v-if="store.demoFixturesEnabled && !store.isAmazonPure" class="pt-0.5">
      <router-link to="/demo" class="text-[10px] font-mono text-slate-400 hover:text-slate-600 underline underline-offset-2">
        Demo &amp; Merchant Hub
      </router-link>
    </div>
  </footer>
</template>

<script setup lang="ts">
import { ShieldCheck } from 'lucide-vue-next'
import { computed } from 'vue'
import { safetyNotice } from '@shared/task-runner/legacyPresentation'
import { useGuideStore } from '../stores/useGuideStore'

const store = useGuideStore()

const legalLine = computed(() => safetyNotice(store.product, store.lang))
</script>
