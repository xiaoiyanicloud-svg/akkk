<template>
  <div class="relative w-full h-full bg-[#111318] overflow-hidden select-none">
    <!-- Subtle Technical CAD Grid -->
    <svg class="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 400 250" preserveAspectRatio="none">
      <defs>
        <pattern id="ak-cad-minor" width="20" height="20" patternUnits="userSpaceOnUse">
          <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(255,255,255,0.045)" stroke-width="0.7" />
        </pattern>
        <linearGradient id="ak-brass" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#f59e0b" />
          <stop offset="50%" stop-color="#d97706" />
          <stop offset="100%" stop-color="#92400e" />
        </linearGradient>
        <linearGradient id="ak-steel" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#e4e4e7" />
          <stop offset="50%" stop-color="#a1a1aa" />
          <stop offset="100%" stop-color="#52525b" />
        </linearGradient>
        <linearGradient id="ak-tube" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#f8fafc" />
          <stop offset="55%" stop-color="#cbd5e1" />
          <stop offset="100%" stop-color="#94a3b8" />
        </linearGradient>
      </defs>
      <rect width="400" height="250" fill="url(#ak-cad-minor)" />

      <!-- Crisp Architectural Schematics for Built-in Reference Demos (falls back to photo for merchant uploads) -->
      <template v-if="vectorKey === 'ro_step_1'">
        <!-- Cold Wall Pipe & Brass 3-Way Valve + CW PTFE Wrap -->
        <rect x="44" y="88" width="74" height="64" rx="4" fill="url(#ak-steel)" stroke="#71717a" stroke-width="1.2" />
        <line x1="44" y1="100" x2="118" y2="100" stroke="#ffffff" stroke-opacity="0.35" stroke-width="1" />
        <rect x="118" y="96" width="128" height="48" rx="4" fill="url(#ak-brass)" stroke="#78350f" stroke-width="1.2" />
        <!-- PTFE Clockwise Tape Ribbons -->
        <g stroke="#ffffff" stroke-width="2.5" stroke-opacity="0.9">
          <line x1="158" y1="95" x2="168" y2="145" />
          <line x1="168" y1="95" x2="178" y2="145" />
          <line x1="178" y1="95" x2="188" y2="145" />
          <line x1="188" y1="95" x2="198" y2="145" />
        </g>
        <!-- Blue Shutoff Handle + 1/4 PE Tube -->
        <rect x="168" y="64" width="22" height="32" rx="3" fill="#2563eb" stroke="#1d4ed8" stroke-width="1" />
        <rect x="246" y="106" width="110" height="28" rx="3" fill="url(#ak-tube)" />
        <text x="180" y="54" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="10" font-weight="700">12-15x CW</text>
        <text x="301" y="124" text-anchor="middle" fill="#18181b" font-family="monospace" font-size="9" font-weight="700">3/8 PE TUBE</text>
      </template>

      <template v-else-if="vectorKey === 'ro_step_2'">
        <!-- Quick-Connect Housing + 18mm Insert + Blue C-Clip -->
        <rect x="52" y="78" width="112" height="84" rx="6" fill="url(#ak-steel)" stroke="#52525b" stroke-width="1.2" />
        <rect x="164" y="86" width="22" height="68" rx="2" fill="#e4e4e7" stroke="#52525b" stroke-width="1" />
        <!-- Blue Locking C-Clip -->
        <rect x="186" y="80" width="12" height="80" rx="2" fill="#2563eb" stroke="#1d4ed8" stroke-width="1.2" />
        <!-- Inserted PE Tube with 18mm shoulder mark -->
        <rect x="198" y="100" width="146" height="40" rx="3" fill="url(#ak-tube)" />
        <line x1="198" y1="100" x2="198" y2="140" stroke="#059669" stroke-width="2.5" />
        <!-- Dimension Caliper -->
        <line x1="164" y1="168" x2="198" y2="168" stroke="#38bdf8" stroke-width="1.2" />
        <text x="181" y="181" text-anchor="middle" fill="#38bdf8" font-family="monospace" font-size="9" font-weight="700">ZERO GAP · CLIP LOCKED</text>
      </template>

      <template v-else-if="vectorKey === 'ro_step_3' || vectorKey === 'ro_ops_1'">
        <!-- Main Tankless Chassis + Valve Flow / Filter Replacement -->
        <rect x="74" y="54" width="136" height="138" rx="10" fill="#27272a" stroke="#52525b" stroke-width="1.4" />
        <rect x="92" y="72" width="100" height="44" rx="4" fill="#18181b" stroke="#3f3f46" stroke-width="1" />
        <circle cx="116" cy="94" r="7" fill="#10b981" />
        <circle cx="142" cy="94" r="7" fill="#3b82f6">
          <animate attributeName="opacity" values="1;0.35;1" dur="1.8s" repeatCount="indefinite" />
        </circle>
        <rect x="210" y="108" width="126" height="22" rx="3" fill="url(#ak-tube)" />
        <path d="M 248 119 L 288 119 M 280 113 L 289 119 L 280 125" fill="none" stroke="#0284c7" stroke-width="2.2" stroke-linecap="round">
          <animateTransform attributeName="transform" type="translate" values="-8 0;10 0;-8 0" dur="1.8s" repeatCount="indefinite" />
        </path>
        <text x="274" y="96" text-anchor="middle" fill="#a1a1aa" font-family="monospace" font-size="9">
          {{ vectorKey === 'ro_ops_1' ? '90° TWIST · HOLD RESET 3s' : 'FLUSH 3 MIN · PURGE AIR' }}
        </text>
      </template>

      <template v-else-if="vectorKey === 'h1_step_1'">
        <!-- Brass Multi-Rib Fuel Barb + Clear Fuel Line + Worm Clamp -->
        <rect x="52" y="96" width="84" height="54" rx="4" fill="#27272a" stroke="#52525b" stroke-width="1.2" />
        <polygon points="136,102 184,96 184,150 136,144" fill="url(#ak-brass)" stroke="#78350f" stroke-width="1" />
        <polygon points="184,104 206,112 206,134 184,142" fill="url(#ak-brass)" stroke="#78350f" stroke-width="1" />
        <!-- Clear Fuel Tube seated completely over shoulder -->
        <rect x="142" y="100" width="198" height="46" rx="4" fill="rgba(224,242,254,0.38)" stroke="#7dd3fc" stroke-width="1.6" />
        <!-- Inner Fuel Flow Core -->
        <line x1="208" y1="123" x2="328" y2="123" stroke="#f59e0b" stroke-width="3" stroke-dasharray="6 4">
          <animate attributeName="stroke-dashoffset" values="20;0" dur="1.4s" repeatCount="indefinite" />
        </line>
        <!-- Stainless Worm Clamp in Inner Groove -->
        <rect x="160" y="95" width="16" height="56" rx="2" fill="url(#ak-steel)" stroke="#e4e4e7" stroke-width="1.2" />
        <text x="242" y="168" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="9" font-weight="700">SEATED PAST BARB SHOULDER · ZERO AIR LEAK</text>
      </template>

      <template v-else-if="vectorKey === 'h1_step_2' || vectorKey === 'h1_ops_1'">
        <!-- H1 Heater Body + Exhaust Downslope vs Clean Intake Separation -->
        <rect x="64" y="68" width="144" height="92" rx="8" fill="#27272a" stroke="#52525b" stroke-width="1.4" />
        <rect x="82" y="84" width="38" height="38" rx="19" fill="#18181b" stroke="#f59e0b" stroke-width="1.5" />
        <!-- Hot Exhaust Slope Down -->
        <path d="M 208 136 L 340 162" stroke="url(#ak-steel)" stroke-width="14" stroke-linecap="round" />
        <!-- Cold Air Intake Separation >= 20cm -->
        <path d="M 208 88 L 336 78" stroke="#38bdf8" stroke-width="8" stroke-linecap="round" stroke-opacity="0.7" />
        <line x1="316" y1="84" x2="316" y2="152" stroke="#f59e0b" stroke-width="1.2" stroke-dasharray="3 2" />
        <text x="285" y="122" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="9" font-weight="700">
          {{ vectorKey === 'h1_ops_1' ? '5-MIN FAN COOLDOWN' : 'EXHAUST >= 20cm' }}
        </text>
      </template>
    </svg>

    <!-- Merchant Uploaded Real Photo or Fallback Diagram Image -->
    <img
      v-if="!vectorKey"
      :src="posterUrl"
      :alt="title"
      crossorigin="anonymous"
      class="w-full h-full object-contain bg-zinc-950"
    />

    <!-- Corner CAD Registration Ticks -->
    <div class="pointer-events-none absolute top-2 left-2 w-2.5 h-2.5 border-t border-l border-zinc-500/70" />
    <div class="pointer-events-none absolute top-2 right-2 w-2.5 h-2.5 border-t border-r border-zinc-500/70" />
    <div class="pointer-events-none absolute bottom-2 left-2 w-2.5 h-2.5 border-b border-l border-zinc-500/70" />
    <div class="pointer-events-none absolute bottom-2 right-2 w-2.5 h-2.5 border-b border-r border-zinc-500/70" />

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
        class="relative -top-2 inline-flex items-center justify-center w-5 h-5 rounded-full bg-amber-500 text-zinc-950 font-mono text-[10px] font-bold shadow"
      >
        {{ String(idx + 1).padStart(2, '0') }}
      </span>
    </button>

    <div
      v-if="hotspots.length"
      class="absolute top-2.5 left-2.5 z-10 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-zinc-950/85 backdrop-blur-sm border border-white/15 text-[11px] font-medium text-zinc-100"
    >
      <span class="inline-flex items-center justify-center w-4 h-4 rounded-full bg-amber-500 text-zinc-950 font-mono text-[9px] font-bold">
        {{ String((activeIndex ?? 0) + 1).padStart(2, '0') }}
      </span>
      <span>{{ store.tText((hotspots[activeIndex ?? 0] || hotspots[0]).label) }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { HotspotItem } from '../types/guide'

const props = withDefaults(
  defineProps<{
    stepId?: string
    posterUrl: string
    title?: string
    hotspots: HotspotItem[]
  }>(),
  {
    stepId: '',
    title: 'Hardware schematic',
  },
)

const store = useGuideStore()
const activeIndex = ref(0)

const KNOWN_CAD = new Set(['ro_step_1', 'ro_step_2', 'ro_step_3', 'ro_ops_1', 'h1_step_1', 'h1_step_2', 'h1_ops_1'])
const vectorKey = computed(() => {
  if (props.posterUrl.includes('/cdn/merchant/')) return ''
  return KNOWN_CAD.has(props.stepId) ? props.stepId : ''
})
</script>
