<template>
  <svg v-if="!category" aria-hidden="true" width="27" height="27" viewBox="0 0 32 32" color="#2563EB">
    <path d="M25 19a11 11 0 1 1-11-13" fill="none" stroke="currentColor" stroke-width="2.7" stroke-linecap="round"/>
    <circle cx="13.6" cy="17" r="4.4" fill="currentColor"/><path d="M23 1Q24 8 31 9Q24 10 23 17Q22 10 15 9Q22 8 23 1" fill="currentColor"/>
  </svg>
  <svg v-else viewBox="0 0 48 48" width="42" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="1.7" stroke-linecap="round" aria-hidden="true">
    <g v-if="category === 'install'">
      <path d="M5 16l18-9 19 9-19 9z" fill="#EDF3FF"/><path d="M5 16v18l18 9 7-3m-7-15v18m19-27v8M14 12l19 9v6"/>
      <path stroke="#2563EB" stroke-width="2" d="M42 28a6 6 0 0 1-7 8l-6 7-4-4 7-6a6 6 0 0 1 8-7l-4 4 3 2z"/>
    </g>
    <g v-else-if="category === 'use'">
      <path d="M6 7h30a4 4 0 0 1 4 4v20H6z" fill="#EDF3FF"/><path d="M6 13h34M12 37h12m-6-6v6"/>
      <path d="M19 17l8 5-8 5z" fill="#2563EB" stroke="#2563EB"/><circle cx="37" cy="35" r="8" fill="white"/><path d="M37 31v5l3 1" stroke="#2563EB"/>
    </g>
    <g v-else-if="category === 'manual'">
      <path d="M5 9q12-3 19 3 7-6 19-3v30q-12-3-19 3Q17 36 5 39z" fill="#EDF3FF"/><path d="M24 12v30m6-24 7-2m-7 8 7-2m-7 8 7-2M11 16l7 2m-7 4 7 2" stroke="#2563EB"/>
    </g>
    <g v-else>
      <circle cx="21" cy="21" r="15" fill="#EDF3FF"/><path d="M32 31l4 4m-2 2 4-4 7 7-4 4z"/><path d="M10 22h6l3-9 5 17 3-8h5" stroke-width="2.3" stroke="#2563EB"/>
    </g>
  </svg>
</template>
<script setup lang="ts">
import type { GuideCategory } from './taskRunnerModel'
defineProps<{ category?: GuideCategory }>()
</script>
