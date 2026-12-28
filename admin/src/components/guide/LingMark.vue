<template>
  <svg aria-hidden="true" :width="size" :height="size" viewBox="0 0 32 32" style="flex: none; color: #2563eb">
    <path d="M25 19a11 11 0 1 1-11-13" fill="none" stroke="currentColor" stroke-width="2.7" stroke-linecap="round" />
    <circle cx="13.6" cy="17" r="4.4" fill="currentColor" />
    <path d="M23 1Q24 8 31 9Q24 10 23 17Q22 10 15 9Q22 8 23 1" fill="currentColor" />
  </svg>
</template>
<script setup lang="ts">
withDefaults(defineProps<{size?:number}>(),{size:27})
</script>
