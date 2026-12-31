<template>
  <div class="ling-flow ask-card">
    <div v-if="model" class="ling-head"><GuideMark/>{{ gText('问小灵', 'Ask Ling') }}<small>{{ gText(`${model} 专属 AI`, `${model} AI`) }}</small></div>
    <form class="pending" @submit.prevent="ask">
      <input v-model="text" type="text" name="question" :placeholder="placeholder || gText('说说你遇到的情况', 'Describe your issue')"
        :aria-label="label || gText('问小灵', 'Ask Ling')" maxlength="500" enterkeyhint="send" autocomplete="off" :disabled="busy"
        @focus="reveal" @input="error = ''" />
      <button v-if="photo" :aria-label="gText('看图认款', 'Identify by photo')" type="button" :disabled="busy" @click="$emit('photo')">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="4"/></svg>
      </button>
      <button class="send" :aria-label="gText('提交问题', 'Submit question')" type="submit" :disabled="busy"><GuideIcon name="arrow"/></button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
    <slot/>
  </div>
</template>
<script setup lang="ts">
import { ref } from 'vue'
import GuideIcon from './GuideIcon.vue'
import GuideMark from './GuideMark.vue'
import { gText } from './guideI18n'
const props = defineProps<{ model?: string; initial?: string; placeholder?: string; label?: string; photo?: boolean; busy?: boolean }>()
const emit = defineEmits<{ ask: [text: string]; photo: [] }>()
const text = ref(props.initial || '')
const error = ref('')
function ask() {
  if (!text.value.trim()) { error.value = gText('先写下遇到的问题。', 'Please enter your question first.'); return }
  emit('ask', text.value.trim())
}
function reveal(e: FocusEvent) {
  const el = e.currentTarget as HTMLInputElement
  setTimeout(() => { if (el === document.activeElement) el.scrollIntoView({ block: 'center' }) }, 250)
}
</script>
<style scoped src="./ling.css"></style>
<style scoped>
.ling-flow.ask-card { border:1px solid #B7CEFF; background:white; box-shadow:0 3px 9px #2563eb0a; border-radius:14px; padding:12px 13px 9px; gap:8px; }
.pending { display:flex; gap:4px; padding:5px 5px 5px 11px; align-items:center; border:1px solid #EAECF0; border-radius:10px; background:#F8F9FB; }
.pending:focus-within { border-color:#2563EB; }
.pending input { border:0; background:transparent; min-height:38px; min-width:0; flex:1; padding:0; font-size:16px; outline:none; }
.pending button { width:37px; height:37px; display:grid; place-items:center; border-radius:9px; }
.send { background:#111827; color:white; }
.send svg { transform:rotate(-90deg); }
@container (max-width:355px) { .ask-card { padding:11px 10px 8px; } }
</style>
