<template>
  <footer class="pt-6 pb-8 px-4 text-center text-[11px] text-zinc-400 leading-relaxed space-y-1.5">
    <div>{{ t('legal.footer') }}</div>
    <div v-if="!store.isAmazonPure" class="pt-1">
      <router-link to="/demo" class="text-[10px] font-mono text-zinc-400 hover:text-zinc-600 underline underline-offset-2">
        Showcase & Admin Hub
      </router-link>
    </div>
  </footer>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { useGuideStore } from '../stores/useGuideStore'

const { t } = useI18n()
const store = useGuideStore()
</script>
