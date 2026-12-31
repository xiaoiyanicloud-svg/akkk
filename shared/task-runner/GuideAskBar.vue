<template>
  <button class="ling-bar" :disabled="busy" @click="$emit('ask')">
    <GuideMark />
    <span><b>{{ question || gText('说说想问的问题', 'Ask a question') }}</b></span>
    <em>{{ gText('问小灵', 'Ask Ling') }}</em><GuideIcon name="next" :size="15"/>
  </button>
</template>
<script setup lang="ts">
import GuideMark from './GuideMark.vue'
import GuideIcon from './GuideIcon.vue'
import { gText } from './guideI18n'
defineProps<{ title: string; question?: string; busy?: boolean }>()
defineEmits<{ ask: [] }>()
</script>
<style scoped>
.ling-bar { width:100%; display:flex; gap:10px; align-items:center; min-height:54px; padding:10px 16px calc(10px + env(safe-area-inset-bottom)); text-align:left; background:white; border-top:1px solid #EAECF0; font-size:14px; color:#111827; }
.ling-bar span { flex:1; min-width:0; }
.ling-bar b { font-weight:600; }
.ling-bar em { font-style:normal; color:#2563EB; font-size:13px; flex-shrink:0; }
</style>
