<template>
  <div class="space-y-3">
    <!-- Top Toolbar -->
    <div class="flex items-center justify-between gap-2">
      <div class="flex items-center gap-1.5 text-xs font-semibold text-[#111827] min-w-0">
        <Crosshair class="w-3.5 h-3.5 text-[#2563EB] shrink-0" />
        <span class="truncate">配图与标点</span>
        <span v-if="hotspots.length" class="text-[11px] font-mono font-normal text-[#6B7280]">
          ({{ hotspots.length }}/5)
        </span>
      </div>

      <div class="flex items-center gap-1.5 shrink-0">
        <button
          v-if="posterUrl"
          type="button"
          class="h-7.5 px-2.5 rounded-lg bg-white border border-[#E5E7EB] hover:border-[#2563EB] text-[11px] font-medium text-[#374151] hover:text-[#2563EB] inline-flex items-center gap-1 cursor-pointer transition whitespace-nowrap"
          @click="showFullscreen = true"
        >
          <Maximize2 class="w-3 h-3" />
          <span>全屏标点</span>
        </button>

        <label
          class="h-7.5 px-2.5 rounded-lg bg-[#F5F6F8] border border-[#E5E7EB] hover:border-[#2563EB] text-[11px] font-medium text-[#111827] hover:text-[#2563EB] inline-flex items-center gap-1 cursor-pointer transition whitespace-nowrap"
          :class="{ 'opacity-60 pointer-events-none': uploading }"
        >
          <Loader2 v-if="uploading" class="w-3 h-3 animate-spin text-[#2563EB]" />
          <Upload v-else class="w-3 h-3" />
          <span>{{ uploading ? '上传中...' : '更换' }}</span>
          <input type="file" accept="image/*" class="hidden" :disabled="uploading" @change="$emit('upload-poster', $event)" />
        </label>

        <button
          v-if="posterUrl"
          type="button"
          title="清除图纸"
          class="w-7.5 h-7.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#FEF2F2] text-[#9CA3AF] hover:text-[#B91C1C] inline-flex items-center justify-center cursor-pointer transition"
          @click="$emit('clear-poster')"
        >
          <Trash2 class="w-3.5 h-3.5" />
        </button>
      </div>
    </div>

    <!-- Inline Diagram Canvas (Compact height on mobile, crisp tooltip only when editing or hovering) -->
    <div
      ref="inlineCanvasRef"
      class="relative w-full h-44 sm:h-56 rounded-[10px] overflow-hidden border border-[#E5E7EB] bg-[#111827] cursor-crosshair select-none touch-none"
      @pointerdown="onCanvasPointerDown"
      @pointerup="onCanvasPointerUp($event, inlineCanvasRef)"
    >
      <img
        v-if="posterUrl"
        v-owner-media="posterUrl"
        alt="步骤图纸"
        draggable="false"
        class="w-full h-full object-contain pointer-events-none"
      />
      <div v-else class="w-full h-full flex items-center justify-center px-4 text-center text-xs text-slate-400">
        暂无图纸，点击右上角「更换」上传（JPG/PNG/WebP，≤10 MiB）
      </div>

      <!-- Numbered Hotspot Dots (1..5), Tooltip Shown Only on Hover or When Editing -->
      <div
        v-for="(hs, hIdx) in hotspots"
        :key="hIdx"
        class="group absolute -translate-x-1/2 -translate-y-1/2 cursor-grab active:cursor-grabbing z-10"
        :style="{ left: `${hs.x_pct}%`, top: `${hs.y_pct}%` }"
        @pointerdown.stop="startDragHotspot($event, Number(hIdx), inlineCanvasRef)"
        @pointermove="onDragHotspot"
        @pointerup.stop="endDragHotspot"
        @pointercancel.stop="endDragHotspot"
        @click.stop="toggleSelectHotspot(Number(hIdx))"
      >
        <div
          v-if="readI18n(hs.label, editLang)"
          class="pointer-events-none absolute left-1/2 -translate-x-1/2 bottom-full mb-1.5 px-2 py-0.5 rounded-md bg-black/85 text-white text-[10px] font-medium whitespace-nowrap shadow z-20 transition-opacity"
          :class="editingHotspotIdx === Number(hIdx) ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'"
        >
          {{ readI18n(hs.label, editLang) }}
        </div>
        <div
          class="w-6 h-6 rounded-full border-2 flex items-center justify-center font-mono text-[11px] font-bold shadow transition-transform"
          :class="
            activeIdx === Number(hIdx)
              ? 'bg-[#2563EB] border-white text-white scale-110'
              : 'bg-amber-400 border-[#111827] text-[#111827] hover:scale-105'
          "
        >
          {{ Number(hIdx) + 1 }}
        </div>
      </div>
    </div>

    <!-- Progressive Hotspot Pills Bar (Input Row Collapsed by Default Until Pill Clicked) -->
    <div v-if="hotspots.length || posterUrl" class="space-y-2">
      <div class="flex flex-wrap items-center justify-between gap-1.5">
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="(hs, hIdx) in hotspots"
            :key="hIdx"
            type="button"
            class="h-7 px-2.5 rounded-lg text-[11px] font-medium inline-flex items-center gap-1 border transition cursor-pointer"
            :class="
              editingHotspotIdx === Number(hIdx)
                ? 'bg-[#111827] text-white border-[#111827]'
                : 'bg-[#F9FAFB] text-[#374151] border-[#E5E7EB] hover:border-[#2563EB]'
            "
            @click="toggleEditHotspot(Number(hIdx))"
          >
            <span class="font-mono font-bold">{{ Number(hIdx) + 1 }}</span>
            <span class="max-w-[110px] truncate">{{ readI18n(hs.label, editLang) || '未命名' }}</span>
          </button>
          <span v-if="!hotspots.length" class="text-[11px] text-[#9CA3AF]">
            点击图纸空白处即可添加标点（最多 5 个）
          </span>
        </div>

        <span v-if="hotspots.length && editingHotspotIdx === null" class="text-[10px] text-[#9CA3AF]">
          点胶囊可改文案
        </span>
      </div>

      <div
        v-if="editingHotspotIdx !== null && activeHotspot"
        class="ak-inset border border-[#E5E7EB] p-2.5 flex flex-wrap items-center gap-2"
      >
        <span class="w-5 h-5 rounded-full bg-[#2563EB] text-white font-mono text-[10px] font-bold flex items-center justify-center shrink-0">
          {{ activeIdx + 1 }}
        </span>
        <input
          :value="readI18n(activeHotspot.label, editLang)"
          type="text"
          :placeholder="editLang === 'zh' ? '输入该热点提示文案' : 'Hotspot label'"
          class="flex-1 min-w-[140px] h-8 px-2.5 rounded-lg border border-[#E5E7EB] bg-white text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
          @input="updateHotspotLabel(activeIdx, ($event.target as HTMLInputElement).value)"
        />
        <button
          type="button"
          title="删除此热点"
          class="h-8 px-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#FEF2F2] text-xs text-[#B91C1C] inline-flex items-center gap-1 cursor-pointer shrink-0"
          @click="removeHotspot(activeIdx)"
        >
          <Trash2 class="w-3.5 h-3.5" />
          <span>删点</span>
        </button>
        <button
          type="button"
          class="h-8 px-2.5 rounded-lg bg-[#111827] text-white text-xs font-medium cursor-pointer shrink-0"
          @click="editingHotspotIdx = null"
        >
          收起
        </button>
      </div>
    </div>

    <!-- Fullscreen Precision Hotspot Modal -->
    <div
      v-if="showFullscreen"
      class="fixed inset-0 z-50 bg-black/85 backdrop-blur-xs flex flex-col p-4 select-none"
      @click.self="showFullscreen = false"
    >
      <div class="w-full max-w-4xl mx-auto bg-white rounded-xl border border-[#EAECF0] overflow-hidden flex flex-col max-h-[92vh]">
        <div class="px-4 py-3 border-b border-[#EAECF0] flex items-center justify-between gap-2 shrink-0">
          <div class="min-w-0">
            <h3 class="text-sm font-bold text-[#111827] m-0">全屏精准标点（最多 5 个热点）</h3>
            <p class="text-[11px] text-[#6B7280] m-0 mt-0.5">
              点击图纸空白处新增标点，按住编号圆点拖拽微调位置
            </p>
          </div>
          <button
            type="button"
            class="h-8 px-3 rounded-lg bg-[#111827] text-white text-xs font-semibold cursor-pointer"
            @click="showFullscreen = false"
          >
            完成标点
          </button>
        </div>

        <div class="p-4 bg-[#111827] flex-1 min-h-0 flex items-center justify-center">
          <div
            ref="fullCanvasRef"
            class="relative w-full h-[58vh] rounded-lg overflow-hidden cursor-crosshair select-none touch-none"
            @pointerdown="onCanvasPointerDown"
            @pointerup="onCanvasPointerUp($event, fullCanvasRef)"
          >
            <img
              v-if="posterUrl"
              v-owner-media="posterUrl"
              alt="全屏图纸"
              draggable="false"
              class="w-full h-full object-contain pointer-events-none"
            />
            <div
              v-for="(hs, hIdx) in hotspots"
              :key="hIdx"
              class="group absolute -translate-x-1/2 -translate-y-1/2 cursor-grab active:cursor-grabbing z-10"
              :style="{ left: `${hs.x_pct}%`, top: `${hs.y_pct}%` }"
              @pointerdown.stop="startDragHotspot($event, Number(hIdx), fullCanvasRef)"
              @pointermove="onDragHotspot"
              @pointerup.stop="endDragHotspot"
              @pointercancel.stop="endDragHotspot"
              @click.stop="activeIdx = Number(hIdx)"
            >
              <div
                v-if="readI18n(hs.label, editLang)"
                class="pointer-events-none absolute left-1/2 -translate-x-1/2 bottom-full mb-1.5 px-2 py-0.5 rounded bg-black/90 text-white text-[11px] font-medium whitespace-nowrap shadow"
              >
                {{ readI18n(hs.label, editLang) }}
              </div>
              <div
                class="w-7 h-7 rounded-full border-2 flex items-center justify-center font-mono text-xs font-bold shadow"
                :class="
                  activeIdx === Number(hIdx)
                    ? 'bg-[#2563EB] border-white text-white scale-110'
                    : 'bg-amber-400 border-[#111827] text-[#111827]'
                "
              >
                {{ Number(hIdx) + 1 }}
              </div>
            </div>
          </div>
        </div>

        <div v-if="activeHotspot" class="px-4 py-3 border-t border-[#EAECF0] bg-[#FAFBFD] flex flex-wrap items-center gap-2 shrink-0">
          <span class="text-xs font-semibold text-[#111827]">标点 {{ activeIdx + 1 }} 文案：</span>
          <input
            :value="readI18n(activeHotspot.label, editLang)"
            type="text"
            class="flex-1 min-w-[200px] h-8.5 px-3 rounded-lg border border-[#EAECF0] bg-white text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
            @input="updateHotspotLabel(activeIdx, ($event.target as HTMLInputElement).value)"
          />
          <button
            type="button"
            class="h-8.5 px-3 rounded-lg border border-[#EAECF0] bg-white hover:bg-[#FEF2F2] text-xs text-[#B91C1C] cursor-pointer"
            @click="removeHotspot(activeIdx)"
          >
            删除此标点
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { vOwnerMedia } from './ownerMedia'
import { Crosshair, Loader2, Maximize2, Trash2, Upload } from 'lucide-vue-next'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { readI18n, type GuideEditLang } from './types'

export interface HotspotPoint {
  x_pct: number
  y_pct: number
  label: Record<string, string>
}

const props = defineProps<{
  posterUrl: string
  hotspots: HotspotPoint[]
  editLang: GuideEditLang
  uploading: boolean
}>()

const emit = defineEmits<{
  (e: 'upload-poster', event: Event): void
  (e: 'clear-poster'): void
  (e: 'update:hotspots', list: HotspotPoint[]): void
}>()

const inlineCanvasRef = ref<HTMLElement | null>(null)
const fullCanvasRef = ref<HTMLElement | null>(null)
const activeIdx = ref(0)
const editingHotspotIdx = ref<number | null>(null)
const showFullscreen = ref(false)

function toggleSelectHotspot(idx: number) {
  activeIdx.value = idx
  editingHotspotIdx.value = editingHotspotIdx.value === idx ? null : idx
}

function toggleEditHotspot(idx: number) {
  if (editingHotspotIdx.value === idx) {
    editingHotspotIdx.value = null
  } else {
    activeIdx.value = idx
    editingHotspotIdx.value = idx
  }
}

let downPos = { x: 0, y: 0 }
let draggingIdx: number | null = null
let draggingContainer: HTMLElement | null = null

const activeHotspot = computed(() => props.hotspots?.[activeIdx.value] || null)

watch(
  () => props.hotspots?.length || 0,
  (len) => {
    if (len === 0) activeIdx.value = 0
    else if (activeIdx.value >= len) activeIdx.value = len - 1
  },
)

function cloneHotspots(): HotspotPoint[] {
  return (props.hotspots || []).map((h) => ({
    x_pct: Number(h.x_pct),
    y_pct: Number(h.y_pct),
    label: { ...(h.label || {}) },
  }))
}

function clampPct(raw: number): number {
  return Number(Math.max(2, Math.min(98, raw)).toFixed(1))
}

function onCanvasPointerDown(e: PointerEvent) {
  downPos = { x: e.clientX, y: e.clientY }
}

function onCanvasPointerUp(e: PointerEvent, container: HTMLElement | null) {
  if (!props.posterUrl || !container || draggingIdx !== null) return
  const dist = Math.hypot(e.clientX - downPos.x, e.clientY - downPos.y)
  if (dist > 4) return

  const rect = container.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  const x = clampPct(((e.clientX - rect.left) / rect.width) * 100)
  const y = clampPct(((e.clientY - rect.top) / rect.height) * 100)

  const next = cloneHotspots()
  if (next.length < 5) {
    const n = next.length + 1
    next.push({
      x_pct: x,
      y_pct: y,
      label: { zh: `关注点 ${n}`, en: `Point ${n}` },
    })
    emit('update:hotspots', next)
    activeIdx.value = next.length - 1
    editingHotspotIdx.value = next.length - 1
  } else if (next[activeIdx.value]) {
    next[activeIdx.value].x_pct = x
    next[activeIdx.value].y_pct = y
    emit('update:hotspots', next)
  }
}

function startDragHotspot(e: PointerEvent, idx: number, container: HTMLElement | null) {
  if (!container) return
  activeIdx.value = idx
  draggingIdx = idx
  draggingContainer = container
  ;(e.currentTarget as HTMLElement | null)?.setPointerCapture?.(e.pointerId)
}

function onDragHotspot(e: PointerEvent) {
  if (draggingIdx === null || !draggingContainer) return
  const rect = draggingContainer.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  const x = clampPct(((e.clientX - rect.left) / rect.width) * 100)
  const y = clampPct(((e.clientY - rect.top) / rect.height) * 100)
  const next = cloneHotspots()
  if (!next[draggingIdx]) return
  next[draggingIdx].x_pct = x
  next[draggingIdx].y_pct = y
  emit('update:hotspots', next)
}

function endDragHotspot() {
  draggingIdx = null
  draggingContainer = null
}

function updateHotspotLabel(idx: number, value: string) {
  const next = cloneHotspots()
  if (!next[idx]) return
  next[idx].label[props.editLang] = value
  emit('update:hotspots', next)
}

function removeHotspot(idx: number) {
  const next = cloneHotspots()
  next.splice(idx, 1)
  emit('update:hotspots', next)
  activeIdx.value = Math.max(0, Math.min(idx, next.length - 1))
  if (next.length === 0) {
    editingHotspotIdx.value = null
  } else if (editingHotspotIdx.value !== null) {
    editingHotspotIdx.value = activeIdx.value
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && showFullscreen.value) {
    showFullscreen.value = false
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>
