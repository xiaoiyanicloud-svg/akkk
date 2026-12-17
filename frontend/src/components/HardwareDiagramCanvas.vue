<template>
  <div class="relative w-full h-full bg-[#0f141c] overflow-hidden select-none">
    <!-- Precision CAD Schematic Stage -->
    <svg class="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 400 250" preserveAspectRatio="xMidYMid meet">
      <defs>
        <pattern id="ak-cad-minor" width="20" height="20" patternUnits="userSpaceOnUse">
          <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(148,163,184,0.08)" stroke-width="0.7" />
        </pattern>
        <linearGradient id="ak-brass" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#fbbf24" />
          <stop offset="50%" stop-color="#d97706" />
          <stop offset="100%" stop-color="#92400e" />
        </linearGradient>
        <linearGradient id="ak-steel" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#f1f5f9" />
          <stop offset="50%" stop-color="#94a3b8" />
          <stop offset="100%" stop-color="#475569" />
        </linearGradient>
        <linearGradient id="ak-tube" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ffffff" />
          <stop offset="60%" stop-color="#e2e8f0" />
          <stop offset="100%" stop-color="#94a3b8" />
        </linearGradient>
      </defs>
      <rect width="400" height="250" fill="url(#ak-cad-minor)" />

      <!-- RO-600G Step 1: Cold Wall Pipe & Brass 3-Way Valve + Clockwise PTFE Tape -->
      <template v-if="vectorKey === 'ro_step_1'">
        <rect x="38" y="92" width="76" height="62" rx="4" fill="url(#ak-steel)" stroke="#94a3b8" stroke-width="1.2" />
        <text x="76" y="127" text-anchor="middle" fill="#0f172a" font-family="monospace" font-size="8.5" font-weight="700">WALL VALVE</text>
        <rect x="114" y="100" width="134" height="46" rx="4" fill="url(#ak-brass)" stroke="#78350f" stroke-width="1.2" />
        <!-- Clockwise PTFE Sealant Ribbons -->
        <g stroke="#ffffff" stroke-width="2.8" stroke-opacity="0.95">
          <line x1="154" y1="99" x2="164" y2="147" />
          <line x1="164" y1="99" x2="174" y2="147" />
          <line x1="174" y1="99" x2="184" y2="147" />
          <line x1="184" y1="99" x2="194" y2="147" />
          <line x1="194" y1="99" x2="204" y2="147" />
        </g>
        <!-- Clockwise Rotation Arrow -->
        <path d="M 158 76 Q 180 62 202 76" fill="none" stroke="#fbbf24" stroke-width="1.8" />
        <polygon points="202,76 196,71 198,80" fill="#fbbf24" />
        <!-- Blue Quarter-Turn Lever + 3/8 PE Feed Tube -->
        <rect x="122" y="66" width="22" height="34" rx="4" fill="#2563eb" stroke="#60a5fa" stroke-width="1.2" />
        <rect x="248" y="109" width="114" height="28" rx="3" fill="url(#ak-tube)" />
        <text x="180" y="57" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="9.5" font-weight="700">PTFE 12-15x CW</text>
        <text x="305" y="126" text-anchor="middle" fill="#1e293b" font-family="monospace" font-size="9" font-weight="700">3/8" PE FEED</text>
      </template>

      <!-- RO-600G Step 2: 18mm Deep Push-Fit + Blue C-Lock Clip -->
      <template v-else-if="vectorKey === 'ro_step_2'">
        <rect x="46" y="80" width="114" height="86" rx="8" fill="url(#ak-steel)" stroke="#64748b" stroke-width="1.4" />
        <text x="103" y="126" text-anchor="middle" fill="#0f172a" font-family="monospace" font-size="9" font-weight="700">INLET PORT</text>
        <rect x="160" y="88" width="20" height="70" rx="2" fill="#e2e8f0" stroke="#64748b" stroke-width="1.2" />
        <!-- Blue Locking C-Clip -->
        <rect x="180" y="80" width="13" height="86" rx="3" fill="#2563eb" stroke="#93c5fd" stroke-width="1.3" />
        <!-- Fully Seated PE Tube -->
        <rect x="193" y="103" width="156" height="40" rx="3" fill="url(#ak-tube)" />
        <line x1="193" y1="103" x2="193" y2="143" stroke="#10b981" stroke-width="3" />
        <!-- Insertion Force Arrow -->
        <path d="M 294 123 L 236 123 M 244 117 L 235 123 L 244 129" fill="none" stroke="#0284c7" stroke-width="2.2" stroke-linecap="round" />
        <!-- Caliper Measurement -->
        <line x1="160" y1="178" x2="193" y2="178" stroke="#38bdf8" stroke-width="1.4" />
        <line x1="160" y1="173" x2="160" y2="183" stroke="#38bdf8" stroke-width="1.4" />
        <line x1="193" y1="173" x2="193" y2="183" stroke="#38bdf8" stroke-width="1.4" />
        <text x="200" y="196" text-anchor="middle" fill="#38bdf8" font-family="monospace" font-size="9.5" font-weight="700">18mm SEATED · BLUE CLIP LOCKED</text>
      </template>

      <!-- RO-600G 2025 Legacy Batch: Blue Hex Compression Nut -->
      <template v-else-if="vectorKey === 'ro_old_1'">
        <rect x="48" y="86" width="96" height="76" rx="8" fill="url(#ak-steel)" stroke="#64748b" stroke-width="1.3" />
        <polygon points="144,82 184,82 194,98 194,150 184,166 144,166" fill="#2563eb" stroke="#93c5fd" stroke-width="1.4" />
        <line x1="150" y1="102" x2="184" y2="102" stroke="#bfdbfe" stroke-width="1.5" />
        <line x1="150" y1="146" x2="184" y2="146" stroke="#1e3a8a" stroke-width="1.5" />
        <rect x="194" y="104" width="152" height="40" rx="3" fill="url(#ak-tube)" />
        <text x="200" y="192" text-anchor="middle" fill="#60a5fa" font-family="monospace" font-size="9.5" font-weight="700">2025 HEX NUT · TIGHTEN +1/2 TURN (NO C-CLIP)</text>
      </template>

      <!-- RO-600G Step 3 & Daily Filter Care -->
      <template v-else-if="vectorKey === 'ro_step_3' || vectorKey === 'ro_ops_1'">
        <rect x="68" y="48" width="136" height="148" rx="12" fill="#1e293b" stroke="#64748b" stroke-width="1.5" />
        <rect x="86" y="64" width="100" height="42" rx="6" fill="#09090b" stroke="#475569" stroke-width="1.2" />
        <circle cx="110" cy="85" r="6.5" fill="#10b981" />
        <circle cx="134" cy="85" r="6.5" fill="#38bdf8">
          <animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite" />
        </circle>
        <rect x="152" y="79" width="22" height="12" rx="3" fill="#2563eb" />
        <rect x="88" y="116" width="44" height="66" rx="6" fill="#334155" stroke="#64748b" />
        <rect x="140" y="116" width="44" height="66" rx="6" fill="#334155" stroke="#64748b" />
        <rect x="204" y="110" width="138" height="24" rx="3" fill="url(#ak-tube)" />
        <path d="M 244 122 L 296 122 M 288 116 L 297 122 L 288 128" fill="none" stroke="#0284c7" stroke-width="2.4" stroke-linecap="round">
          <animateTransform attributeName="transform" type="translate" values="-8 0;10 0;-8 0" dur="1.6s" repeatCount="indefinite" />
        </path>
        <text x="274" y="96" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="9.5" font-weight="700">
          {{ vectorKey === 'ro_ops_1' ? '90° TWIST · HOLD RESET 3s' : 'FLUSH 3 MIN · PURGE AIR' }}
        </text>
      </template>

      <!-- H1-5KW Step 1: Brass Multi-Rib Fuel Barb + Clear Fuel Line + Worm Clamp -->
      <template v-else-if="vectorKey === 'h1_step_1'">
        <rect x="46" y="96" width="84" height="56" rx="5" fill="#1e293b" stroke="#64748b" stroke-width="1.4" />
        <polygon points="130,102 182,95 182,153 130,146" fill="url(#ak-brass)" stroke="#78350f" stroke-width="1.2" />
        <polygon points="182,104 206,112 206,136 182,144" fill="url(#ak-brass)" stroke="#78350f" stroke-width="1.2" />
        <!-- Clear Softened Fuel Hose Fully Over Shoulder -->
        <rect x="138" y="99" width="208" height="50" rx="5" fill="rgba(186,230,253,0.34)" stroke="#7dd3fc" stroke-width="1.8" />
        <!-- Animated Bubble-Free Diesel Flow -->
        <line x1="210" y1="124" x2="334" y2="124" stroke="#fbbf24" stroke-width="3.2" stroke-dasharray="7 4">
          <animate attributeName="stroke-dashoffset" values="22;0" dur="1.3s" repeatCount="indefinite" />
        </line>
        <!-- Stainless Worm Clamp Locked Behind Shoulder -->
        <rect x="156" y="93" width="16" height="62" rx="2.5" fill="url(#ak-steel)" stroke="#ffffff" stroke-width="1.3" />
        <text x="220" y="182" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="9.5" font-weight="700">COVER ENTIRE BRASS BARB · ZERO AIR LEAK</text>
      </template>

      <!-- H1-5KW Step 2 & Cool-Down Care -->
      <template v-else-if="vectorKey === 'h1_step_2' || vectorKey === 'h1_ops_1'">
        <rect x="58" y="64" width="146" height="94" rx="10" fill="#1e293b" stroke="#64748b" stroke-width="1.5" />
        <rect x="58" y="78" width="146" height="6" fill="#f59e0b" />
        <circle cx="96" cy="116" r="20" fill="#09090b" stroke="#f59e0b" stroke-width="1.6" />
        <!-- Hot Exhaust Sloped Downward -->
        <path d="M 204 138 L 344 166" stroke="url(#ak-steel)" stroke-width="14" stroke-linecap="round" />
        <!-- Cold Air Intake >= 20cm Separation -->
        <path d="M 204 90 L 340 78" stroke="#38bdf8" stroke-width="9" stroke-linecap="round" stroke-opacity="0.78" />
        <line x1="316" y1="84" x2="316" y2="154" stroke="#fbbf24" stroke-width="1.4" stroke-dasharray="4 2" />
        <text x="284" y="122" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="9.5" font-weight="700">
          {{ vectorKey === 'h1_ops_1' ? 'WAIT 3-5 MIN FAN STOP' : 'OUTSIDE · GAP >= 20cm' }}
        </text>
      </template>
    </svg>

    <!-- Merchant Uploaded Real Photo or Fallback Diagram Image -->
    <img
      v-if="!vectorKey"
      :src="posterUrl"
      :alt="title"
      class="w-full h-full object-contain bg-slate-950"
    />

    <!-- Corner CAD Registration Marks -->
    <div class="pointer-events-none absolute top-2 left-2 w-2.5 h-2.5 border-t border-l border-slate-500/70" />
    <div class="pointer-events-none absolute bottom-2 left-2 w-2.5 h-2.5 border-b border-l border-slate-500/70" />

    <!-- Interactive Technical Hotspot Callout Pins -->
    <button
      v-for="(hs, idx) in hotspots"
      :key="idx"
      type="button"
      class="absolute -translate-x-1/2 -translate-y-1/2 z-10"
      :style="{ left: `${hs.x_pct}%`, top: `${hs.y_pct}%` }"
      @click.stop="activeIndex = idx"
    >
      <span class="block w-8 h-8 rounded-full border-2 border-amber-400 bg-amber-400/20 hotspot-pulse" />
      <span
        class="relative -top-2 inline-flex items-center justify-center w-5 h-5 rounded-full bg-amber-400 text-slate-950 font-mono text-[10px] font-extrabold shadow"
      >
        {{ String(idx + 1).padStart(2, '0') }}
      </span>
    </button>

    <!-- Top-Left Active Callout Pill -->
    <div
      v-if="!hideCallout && hotspots.length"
      class="absolute top-2.5 left-2.5 z-10 max-w-[65%] inline-flex items-center gap-1.5 px-2.5 py-1 rounded-xl bg-slate-950/85 backdrop-blur-md border border-white/15 text-[11px] font-medium text-slate-100"
    >
      <span class="shrink-0 inline-flex items-center justify-center w-4 h-4 rounded-full bg-amber-400 text-slate-950 font-mono text-[9px] font-extrabold">
        {{ String((activeIndex ?? 0) + 1).padStart(2, '0') }}
      </span>
      <span class="truncate">{{ store.tText((hotspots[activeIndex ?? 0] || hotspots[0]).label) }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { HotspotItem } from '../types/guide'

const props = withDefaults(
  defineProps<{
    stepId?: string
    posterUrl: string
    title?: string
    hotspots: HotspotItem[]
    activeIndex?: number
    hideCallout?: boolean
  }>(),
  {
    stepId: '',
    title: 'Hardware schematic',
    activeIndex: 0,
    hideCallout: false,
  },
)

const store = useGuideStore()
const activeIndex = ref(props.activeIndex)

watch(
  () => props.activeIndex,
  (val) => {
    if (typeof val === 'number') {
      activeIndex.value = val
    }
  },
)

const KNOWN_CAD = new Set([
  'ro_step_1',
  'ro_step_2',
  'ro_step_3',
  'ro_ops_1',
  'ro_old_1',
  'h1_step_1',
  'h1_step_2',
  'h1_ops_1',
])

const vectorKey = computed(() => {
  if (props.posterUrl.includes('/cdn/merchant/')) return ''
  return KNOWN_CAD.has(props.stepId) ? props.stepId : ''
})
</script>
