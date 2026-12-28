<template>
  <ol :aria-label="intake ? '发布进度' : '改款进度'">
    <li v-for="(title, i) in intake ? ['交资料', '看初稿', '试一遍', '发布'] : ['核对原表', '登记回执', '确认与试走', '授权发布']" :key="title"
        :aria-current="step === i + 1 ? 'step' : undefined" :class="{ checked: step > i + 1 }">
      <span><Check v-if="step > i + 1" :size="13" /><template v-else>{{ i + 1 }}</template></span>
      {{ title }}
    </li>
  </ol>
</template>

<script setup lang="ts">
import { Check } from 'lucide-vue-next'
defineProps<{step: number,intake?:boolean}>()
</script>

<style scoped>
ol { display: flex; gap: 10px; color: #566070; font-size: 13px; padding: 10px 0; margin: 0; }
li { display: flex; flex: 1 1 auto; gap: 7px; align-items: center; }
li:not(:last-child)::after { content: ''; flex: 1; height: 1px; background: #e0e4eb; }
li:last-child { flex: 0 0 auto; }
li span { width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; background: #eaecf0; font: 550 12px/1 Arial; }
li[aria-current], .checked { color: #2563eb; }
li[aria-current] { font-weight: 600; }
li[aria-current] span { background: #2563eb; color: white; }
.checked span { background: #eff5ff; }
@media (max-width: 475px) { ol { display: grid; grid-template-columns: 1fr 1fr; } }
@container guideDesk (max-width: 610px) { ol { gap: 5px; font-size: 12px; } li { gap: 3px; } }
</style>
