<template>
  <van-popup
    :show="show"
    teleport="body"
    position="center"
    class="w-[95vw] max-w-[430px] rounded-2xl overflow-hidden bg-white border border-[#EAECF0]"
    :overlay-style="{ background: 'rgba(17, 24, 39, 0.58)' }"
    @update:show="$emit('update:show', $event)"
  >
    <!-- Top Control Bar -->
    <div class="px-3.5 py-2.5 flex items-center justify-between bg-white text-[#111827] border-b border-[#EAECF0]">
      <div class="min-w-0 pr-2">
        <div class="text-xs font-bold truncate">{{ t('step.tapZoom') }}</div>
        <div class="text-[10.5px] text-[#6B7280] truncate">
          {{
            store.lang === 'zh'
              ? '双指捏合或双击放大 · 单指拖拽平移'
              : store.lang === 'de'
                ? 'Ziehen zum Verschieben · Doppeltippen/Pinch zum Zoomen'
                : 'Pinch or double-tap to zoom · Drag to pan'
          }}
        </div>
      </div>

      <div class="flex items-center gap-1.5 shrink-0">
        <span class="text-[11px] font-mono font-semibold px-2 py-1 rounded-[8px] bg-[#F5F6F8] text-[#111827] tabular-nums">
          {{ Math.round(scale * 100) }}%
        </span>
        <button
          type="button"
          :disabled="!isTransformed"
          class="h-7 px-2 rounded-[8px] border border-[#EAECF0] text-[11px] font-semibold flex items-center gap-1 transition cursor-pointer"
          :class="
            isTransformed
              ? 'bg-[#111827] text-white border-[#111827]'
              : 'bg-[#F5F6F8] text-[#9CA3AF] cursor-not-allowed'
          "
          @click="resetTransform"
        >
          <RotateCcw class="w-3 h-3" />
          <span>{{ store.lang === 'zh' ? '复位' : store.lang === 'de' ? 'Reset' : 'Reset' }}</span>
        </button>
        <button
          type="button"
          aria-label="Close"
          class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center transition cursor-pointer"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>
    </div>

    <!-- Native Touch Gesture Stage (Pinch 1x-3.5x + Pan + Double-Tap 2x/Reset) -->
    <div
      ref="viewportEl"
      class="relative w-full h-[56vh] overflow-hidden bg-[#0F141C] flex items-center justify-center touch-none select-none"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerCancel"
      @wheel.prevent="onWheel"
    >
      <div
        ref="stageEl"
        class="relative origin-center flex items-center justify-center will-change-transform"
        :class="[
          imageUrl ? 'w-full h-full' : 'w-full aspect-[16/10]',
          isInteracting ? '' : 'transition-transform duration-200 ease-out',
        ]"
        :style="{
          transform: `translate3d(${tx}px, ${ty}px, 0) scale(${scale})`,
        }"
      >
        <img
          v-if="imageUrl"
          :src="imageUrl"
          alt=""
          draggable="false"
          class="w-full h-full object-contain pointer-events-none"
        />
        <template v-else>
          <HardwareDiagramCanvas
            :step-id="stepId"
            :poster-url="posterUrl"
            :hotspots="hotspots"
            :active-index="activeHotspotIdx ?? 0"
            :hide-callout="true"
            class="w-full h-full pointer-events-none"
          />
          <!-- Synchronized Pulse Ring on Active Hotspot -->
          <div
            v-if="activeHotspot"
            class="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 z-20"
            :style="{ left: `${activeHotspot.x_pct}%`, top: `${activeHotspot.y_pct}%` }"
          >
            <span class="block w-11 h-11 rounded-full border-2 border-[#2563EB] bg-[#2563EB]/20 animate-ping" />
          </div>
        </template>
      </div>
    </div>

    <!-- Bottom Clickable Hotspot Pills (Locate & Center) -->
    <div
      v-if="!imageUrl && hotspots.length"
      class="px-3 py-2.5 bg-white border-t border-[#EAECF0] flex items-center gap-1.5 overflow-x-auto no-scrollbar"
    >
      <button
        v-for="(hs, idx) in hotspots"
        :key="idx"
        type="button"
        class="shrink-0 inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full text-[11px] font-semibold border transition cursor-pointer"
        :class="
          activeHotspotIdx === idx
            ? 'bg-[#111827] border-[#111827] text-white'
            : 'bg-[#F5F6F8] border-[#EAECF0] text-[#374151] hover:bg-slate-200/70'
        "
        @click="focusHotspot(idx)"
      >
        <span
          class="w-4 h-4 rounded-full font-mono text-[9.5px] font-bold flex items-center justify-center shrink-0"
          :class="activeHotspotIdx === idx ? 'bg-[#2563EB] text-white' : 'bg-white text-[#111827]'"
        >
          {{ String(idx + 1).padStart(2, '0') }}
        </span>
        <span class="max-w-[180px] truncate">{{ store.tText(hs.label) }}</span>
      </button>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { RotateCcw, X } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useGuideStore } from '../stores/useGuideStore'
import type { HotspotItem } from '../types/guide'
import HardwareDiagramCanvas from './HardwareDiagramCanvas.vue'

const props = defineProps<{
  show: boolean
  stepId?: string
  posterUrl: string
  hotspots: HotspotItem[]
  imageUrl?: string
}>()
defineEmits<{ (e: 'update:show', v: boolean): void }>()

const { t } = useI18n()
const store = useGuideStore()

const viewportEl = ref<HTMLElement | null>(null)
const stageEl = ref<HTMLElement | null>(null)
const scale = ref(1)
const tx = ref(0)
const ty = ref(0)
const activeHotspotIdx = ref<number | null>(null)
const isInteracting = ref(false)

const pointers = new Map<number, { x: number; y: number }>()
let gestureStartScale = 1
let gestureStartDist = 0
let dragStartX = 0
let dragStartY = 0
let dragStartTx = 0
let dragStartTy = 0
let movedDist = 0
let lastTapTime = 0
let lastTapX = 0
let lastTapY = 0
let wasPinching = false

const isTransformed = computed(
  () => scale.value > 1.02 || Math.abs(tx.value) > 1 || Math.abs(ty.value) > 1,
)

const activeHotspot = computed(() => {
  if (activeHotspotIdx.value === null) return null
  return props.hotspots[activeHotspotIdx.value] || null
})

function clampOffsets(nextTx: number, nextTy: number, nextScale: number): [number, number] {
  if (nextScale <= 1.01) return [0, 0]
  const vpW = viewportEl.value?.clientWidth || 380
  const vpH = viewportEl.value?.clientHeight || 380
  const stW = stageEl.value?.clientWidth || vpW
  const stH = stageEl.value?.clientHeight || stW * 0.625
  const maxX = Math.max(40, (stW * nextScale - vpW) / 2 + 48)
  const maxY = Math.max(40, (stH * nextScale - vpH) / 2 + 48)
  return [
    Math.max(-maxX, Math.min(maxX, nextTx)),
    Math.max(-maxY, Math.min(maxY, nextTy)),
  ]
}

function resetTransform() {
  scale.value = 1
  tx.value = 0
  ty.value = 0
  activeHotspotIdx.value = null
}

function focusHotspot(idx: number) {
  const hs = props.hotspots[idx]
  if (!hs) return
  activeHotspotIdx.value = idx
  const nextScale = Math.max(scale.value, 2.2)
  const stW = stageEl.value?.clientWidth || viewportEl.value?.clientWidth || 380
  const stH = stageEl.value?.clientHeight || stW * 0.625
  const offsetX = ((50 - hs.x_pct) / 100) * stW * nextScale
  const offsetY = ((50 - hs.y_pct) / 100) * stH * nextScale
  const [cx, cy] = clampOffsets(offsetX, offsetY, nextScale)
  scale.value = nextScale
  tx.value = cx
  ty.value = cy
}

function pointerDist(): number {
  const pts = Array.from(pointers.values())
  if (pts.length < 2) return 0
  return Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y)
}

function onPointerDown(e: PointerEvent) {
  ;(e.currentTarget as HTMLElement)?.setPointerCapture?.(e.pointerId)
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
  isInteracting.value = true

  if (pointers.size === 1) {
    dragStartX = e.clientX
    dragStartY = e.clientY
    dragStartTx = tx.value
    dragStartTy = ty.value
    movedDist = 0
    wasPinching = false
  } else if (pointers.size >= 2) {
    wasPinching = true
    gestureStartDist = Math.max(10, pointerDist())
    gestureStartScale = scale.value
  }
}

function onPointerMove(e: PointerEvent) {
  if (!pointers.has(e.pointerId)) return
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })

  if (pointers.size === 2 && gestureStartDist > 0) {
    const ratio = pointerDist() / gestureStartDist
    const nextScale = Math.max(1, Math.min(3.5, gestureStartScale * ratio))
    scale.value = Number(nextScale.toFixed(3))
    const [cx, cy] = clampOffsets(tx.value, ty.value, scale.value)
    tx.value = cx
    ty.value = cy
  } else if (pointers.size === 1) {
    const dx = e.clientX - dragStartX
    const dy = e.clientY - dragStartY
    movedDist = Math.max(movedDist, Math.hypot(dx, dy))
    if (scale.value > 1.02) {
      const [cx, cy] = clampOffsets(dragStartTx + dx, dragStartTy + dy, scale.value)
      tx.value = cx
      ty.value = cy
    }
  }
}

function onPointerUp(e: PointerEvent) {
  const wasSingle = pointers.size === 1
  pointers.delete(e.pointerId)
  if (pointers.size === 1) {
    const rem = Array.from(pointers.values())[0]
    dragStartX = rem.x
    dragStartY = rem.y
    dragStartTx = tx.value
    dragStartTy = ty.value
  } else if (pointers.size === 0) {
    isInteracting.value = false
  }

  // Unified double-tap / double-click handler (single finger, non-pinch, minimal movement)
  if (wasSingle && !wasPinching && movedDist < 10) {
    const now = Date.now()
    if (
      now - lastTapTime < 280 &&
      Math.hypot(e.clientX - lastTapX, e.clientY - lastTapY) < 28
    ) {
      lastTapTime = 0
      if (scale.value > 1.15) {
        resetTransform()
      } else {
        const rect = viewportEl.value?.getBoundingClientRect()
        const nextScale = 2.0
        if (rect) {
          const relX = rect.left + rect.width / 2 - e.clientX
          const relY = rect.top + rect.height / 2 - e.clientY
          const [cx, cy] = clampOffsets(relX * (nextScale - 1), relY * (nextScale - 1), nextScale)
          tx.value = cx
          ty.value = cy
        }
        scale.value = nextScale
      }
      return
    }
    lastTapTime = now
    lastTapX = e.clientX
    lastTapY = e.clientY
  }
  if (pointers.size === 0) {
    wasPinching = false
  }
}

function onPointerCancel(e: PointerEvent) {
  pointers.delete(e.pointerId)
  if (pointers.size === 1) {
    const rem = Array.from(pointers.values())[0]
    dragStartX = rem.x
    dragStartY = rem.y
    dragStartTx = tx.value
    dragStartTy = ty.value
  } else if (pointers.size === 0) {
    isInteracting.value = false
    wasPinching = false
  }
}

function onWheel(e: WheelEvent) {
  const delta = e.deltaY < 0 ? 0.25 : -0.25
  const nextScale = Math.max(1, Math.min(3.5, scale.value + delta))
  scale.value = Number(nextScale.toFixed(2))
  const [cx, cy] = clampOffsets(tx.value, ty.value, scale.value)
  tx.value = cx
  ty.value = cy
}

watch(
  () => props.show,
  (val) => {
    if (val) {
      pointers.clear()
      isInteracting.value = false
      resetTransform()
    }
  },
)
</script>
