<template>
  <div v-if="media.slot" class="flex min-w-0 items-center gap-2 bg-white border-b border-[#EAECF0] px-3 py-2 text-xs">
    <span role="status" class="min-w-0 flex-1 truncate">{{ media.percent >= 99 ? '正在处理' : '上传中' }} · {{ media.name }}</span>
    <progress aria-label="上传进度" max="100" :value="media.percent" class="w-14 accent-[#2563EB]" />
    <span class="tabular-nums">{{ media.percent }}%</span>
    <button type="button" class="shrink-0 cursor-pointer text-[#2563EB]" @click="media.cancel()">取消上传</button>
  </div>
</template>
<script setup lang="ts">
import type { EditorUpload } from './useEditorUpload'
defineProps<{ media: EditorUpload }>()
</script>
