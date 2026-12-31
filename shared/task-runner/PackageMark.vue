<template>
  <!-- 仅为标记核对示意。文字取自正式版，不模拟未核准的商标或产品图。 -->
  <svg viewBox="0 0 217 116" role="img" :aria-label="gText('外盒印字示意', 'Box marking diagram')">
    <path d="M32 20 50 8h134l-18 12Z" fill="#F8FAFC" stroke="#B9C1CD"/>
    <path d="M166 20l18-12v82l-18 14Z" fill="#9CA8B8" stroke="#B0B8C3"/>
    <path d="M32 20h134v84H32Z" fill="white" stroke="#BDC5CE"/>
    <path d="M32 20h134v18H32Z" fill="#222C39"/>
    <text x="40" y="32" font-family="Arial" font-size="9" letter-spacing="1" fill="white">{{ gText('型号示意', 'SAMPLE') }}</text>
    <rect x="44" y="48" width="89" height="35" stroke="#2563EB" fill="#EFF5FF"/>
    <text x="88" y="71" font-family="Consolas, monospace" :font-size="Math.min(18, 82 / Math.max(1, marking.length))"
      font-weight="bold" text-anchor="middle" fill="#162236">{{ marking }}</text>
    <path d="M44 92h33m3 0h22" stroke="#A8B1BF" stroke-width="3"/>
  </svg>
</template>

<script setup lang="ts">
import { gText } from './guideI18n'
defineProps<{ marking: string }>()
</script>
