<template>
  <button class="ling-bar" :disabled="busy" @click="$emit('ask')">
    <GuideMark />
    <span><b>{{ question || '说说想问的问题' }}</b><small>当前页面 · {{ title }}</small></span>
    <em>问小灵</em><GuideIcon name="next" :size="15"/>
  </button>
</template>
<script setup lang="ts">
import GuideMark from './GuideMark.vue'
import GuideIcon from './GuideIcon.vue'
defineProps<{ title: string; question?: string; busy?: boolean }>()
defineEmits<{ ask: [] }>()
</script>
<style scoped>
.ling-bar { width:100%; display:flex; gap:10px; align-items:center; min-height:68px; padding:12px 16px calc(12px + env(safe-area-inset-bottom)); text-align:left; background:white; border-top:1px solid #EAECF0; font-size:14px; color:#111827; }
.ling-bar span { flex:1; }
.ling-bar b { font-weight:630; }
.ling-bar small { display:block; color:#566070; font-size:12px; margin-top:2px; }
.ling-bar em { font-style:normal; color:#2563EB; font-size:13px; }
</style>
