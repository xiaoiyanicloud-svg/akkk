<template>
  <svg viewBox="0 0 24 24" :width="size" :height="size" aria-hidden="true"
    fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
    <path :d="paths[name]" />
  </svg>
</template>

<script setup lang="ts">
const paths = {
  filter: 'M8 4V2h8v2M7 5h10v3H7zM8 8v11q0 1 2 1h4q2 0 2-1V8M8 12h8M8 16h8M12 20v2',
  help: 'M22 12A10 10 0 1 1 2 12a10 10 0 0 1 20 0zM9 9a3 3 0 0 1 6 0c0 2-3 3-3 5m0 3v.1',
  bulb: 'M9 18c0-4-4-4-4-9a7 7 0 0 1 14 0c0 5-4 5-4 9zm1 3h4M12 18v-6m-2-2 2 2 2-2',
  tool: 'M19 8l-3 3-3-3 3-3a6 6 0 0 0-7 7L3 18l3 3 6-6a6 6 0 0 0 7-7z',
  back: 'M14 5l-7 7 7 7',
  next: 'M9 6l6 6-6 6',
  arrow: 'M4 12h16m-7-7 7 7-7 7',
  guide: 'M2 5q5-2 10 1 5-3 10-1v15q-5-2-10 1-5-3-10-1zM12 6v15',
  chat: 'M19 3H5a3 3 0 0 0-3 3v10a3 3 0 0 0 3 3h2v3l5-3h7a3 3 0 0 0 3-3V6a3 3 0 0 0-3-3zM7 9h10m-10 4h6',
  box: 'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
  support: 'M3 13v-2a9 9 0 0 1 18 0v6a4 4 0 0 1-4 4h-4M4 11h3v6H4a1 1 0 0 1-1-1v-4a1 1 0 0 1 1-1zm16 0h-3v6h3',
  search: 'M17.5 10.5a7 7 0 1 1-14 0 7 7 0 0 1 14 0zM16 16l5 5',
  signal: 'M4 17h16l-2-3v-4a6 6 0 0 0-12 0v4zM10 21h4M12 2v2',
  zoom: 'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5M8 12h8m-4-4v8',
  close: 'M6 6l12 12M6 18 18 6',
  check: 'M4 12l5 5L20 6',
  undo: 'M4 10h10a6 6 0 0 1 6 6v2M9 5l-5 5 5 5',
  copy: 'M9 9h12v12H9zM5 16H3V3h13v2',
  switch: 'M4 7h16l-4-4M20 17H4l4 4',
  task: 'M3 6l2 2 3-4m3 2h10M3 16l2 2 3-4m3 2h10',
  shield: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM9 12l2 2 4-4',
  phone: 'M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z',
  mail: 'M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2zM22 6l-10 7L2 6',
} as const
withDefaults(defineProps<{ name: keyof typeof paths; size?: number }>(), { size: 21 })
</script>
