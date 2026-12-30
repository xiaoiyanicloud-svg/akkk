<template>
  <div
    class="relative overflow-hidden select-none flex items-center justify-center"
    :class="containerClass"
  >
    <!-- Custom Merchant Photo Fallback -->
    <img
      v-if="isCustomPhoto"
      :src="imgUrl"
      :alt="alt"
      class="w-full h-full object-cover"
    />

    <Package v-else-if="!isBuiltin" class="w-5 h-5 text-[#9CA3AF]" aria-hidden="true" />

    <!-- HERO MACHINE ILLUSTRATIONS -->
    <svg
      v-else-if="mode === 'hero' && heroType === 'ro'"
      viewBox="0 0 180 140"
      class="w-full h-full"
      fill="none"
    >
      <defs>
        <linearGradient id="ro-body" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FFFFFF" />
          <stop offset="100%" stop-color="#E2E8F0" />
        </linearGradient>
        <linearGradient id="ro-panel" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1E293B" />
          <stop offset="100%" stop-color="#0F172A" />
        </linearGradient>
      </defs>
      <!-- Subtle technical grid backdrop -->
      <circle cx="92" cy="72" r="56" fill="#EFF6FF" />
      <circle cx="92" cy="72" r="44" stroke="#BFDBFE" stroke-dasharray="3 3" />
      <!-- Tankless RO Main Chassis -->
      <rect x="44" y="18" width="76" height="104" rx="12" fill="url(#ro-body)" stroke="#94A3B8" stroke-width="1.6" />
      <!-- Front Smart Display Bezel -->
      <rect x="55" y="28" width="54" height="28" rx="6" fill="url(#ro-panel)" />
      <circle cx="71" cy="42" r="4" fill="#10B981" />
      <circle cx="84" cy="42" r="4" fill="#38BDF8" />
      <rect x="94" y="39" width="8" height="6" rx="2" fill="#475569" />
      <!-- Dual Quick-Twist Filter Cartridges -->
      <rect x="55" y="63" width="24" height="48" rx="6" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4" />
      <rect x="60" y="69" width="14" height="5" rx="2" fill="#2563EB" />
      <rect x="85" y="63" width="24" height="48" rx="6" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4" />
      <rect x="90" y="69" width="14" height="5" rx="2" fill="#0EA5E9" />
      <!-- Side Push-Fit Port + Blue C-Clip Callout -->
      <rect x="120" y="42" width="11" height="14" rx="2" fill="#F1F5F9" stroke="#64748B" stroke-width="1.3" />
      <rect x="129" y="40" width="4" height="18" rx="1.5" fill="#2563EB" />
      <path d="M133 49 H154 Q160 49 160 55 V86" stroke="#38BDF8" stroke-width="4" stroke-linecap="round" />
      <path d="M133 49 H154 Q160 49 160 55 V86" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round" />
    </svg>

    <svg
      v-else-if="mode === 'hero' && heroType === 'heater'"
      viewBox="0 0 180 140"
      class="w-full h-full"
      fill="none"
    >
      <defs>
        <linearGradient id="h1-case" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#27272A" />
          <stop offset="100%" stop-color="#18181B" />
        </linearGradient>
        <linearGradient id="h1-accent" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#F59E0B" />
          <stop offset="100%" stop-color="#D97706" />
        </linearGradient>
      </defs>
      <circle cx="90" cy="74" r="56" fill="#FEF3C7" fill-opacity="0.55" />
      <!-- Top Carry Handle -->
      <path d="M66 30 V22 Q66 17 72 17 H108 Q114 17 114 22 V30" stroke="#3F3F46" stroke-width="4.5" stroke-linecap="round" />
      <!-- Heater Armored Body -->
      <rect x="34" y="30" width="112" height="72" rx="12" fill="url(#h1-case)" stroke="#52525B" stroke-width="1.6" />
      <rect x="34" y="44" width="112" height="7" fill="url(#h1-accent)" />
      <!-- Hot Air Outlet Grille -->
      <circle cx="66" cy="74" r="18" fill="#09090B" stroke="#71717A" stroke-width="1.5" />
      <line x1="53" y1="68" x2="79" y2="68" stroke="#52525B" stroke-width="1.5" />
      <line x1="51" y1="74" x2="81" y2="74" stroke="#F59E0B" stroke-width="1.5" />
      <line x1="53" y1="80" x2="79" y2="80" stroke="#52525B" stroke-width="1.5" />
      <!-- Rotary Control Panel -->
      <rect x="96" y="58" width="36" height="32" rx="6" fill="#09090B" stroke="#52525B" stroke-width="1.3" />
      <circle cx="114" cy="77" r="7" fill="#27272A" stroke="#F59E0B" stroke-width="1.6" />
      <rect x="103" y="63" width="22" height="5" rx="1.5" fill="#10B981" />
      <!-- Brass Fuel Barb & Exhaust Base -->
      <rect x="46" y="102" width="14" height="10" rx="2" fill="#71717A" />
      <rect x="94" y="102" width="8" height="11" rx="1.5" fill="#D97706" />
      <path d="M98 113 V122 H138" stroke="#38BDF8" stroke-width="3" stroke-linecap="round" />
      <rect x="120" y="102" width="16" height="9" rx="2" fill="#52525B" />
    </svg>

    <svg
      v-else-if="mode === 'hero'"
      viewBox="0 0 180 140"
      class="w-full h-full"
      fill="none"
    >
      <circle cx="90" cy="70" r="52" fill="#F1F5F9" />
      <rect x="46" y="26" width="88" height="88" rx="14" fill="#FFFFFF" stroke="#64748B" stroke-width="1.8" />
      <rect x="60" y="40" width="60" height="24" rx="5" fill="#0F172A" />
      <circle cx="72" cy="52" r="4" fill="#10B981" />
      <rect x="82" y="49" width="26" height="6" rx="2" fill="#38BDF8" />
      <rect x="60" y="74" width="26" height="26" rx="6" fill="#F1F5F9" stroke="#94A3B8" stroke-width="1.4" />
      <rect x="94" y="74" width="26" height="26" rx="6" fill="#FEF3C7" stroke="#F59E0B" stroke-width="1.4" />
    </svg>

    <!-- BATCH CONNECTOR ILLUSTRATIONS -->
    <svg
      v-else-if="mode === 'batch'"
      viewBox="0 0 140 92"
      class="w-full h-full"
      fill="none"
    >
      <template v-if="assetKey.includes('screw')">
        <!-- 2025 Blue Hex Compression Nut Connector -->
        <rect x="14" y="28" width="38" height="36" rx="4" fill="#E2E8F0" stroke="#64748B" stroke-width="1.5" />
        <polygon points="52,22 76,22 82,32 82,60 76,70 52,70" fill="#2563EB" stroke="#1E40AF" stroke-width="1.5" />
        <line x1="56" y1="34" x2="76" y2="34" stroke="#93C5FD" stroke-width="1.5" />
        <line x1="56" y1="58" x2="76" y2="58" stroke="#1E3A8A" stroke-width="1.5" />
        <rect x="82" y="34" width="44" height="24" rx="3" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.5" />
      </template>
      <template v-else-if="assetKey.includes('h1_batch')">
        <!-- Rotary Knob Display Controller -->
        <rect x="30" y="14" width="80" height="64" rx="10" fill="#18181B" stroke="#52525B" stroke-width="1.6" />
        <rect x="44" y="23" width="52" height="14" rx="3" fill="#09090B" stroke="#3F3F46" />
        <text x="70" y="33" text-anchor="middle" fill="#10B981" font-family="monospace" font-size="9" font-weight="700">24.5°C</text>
        <circle cx="70" cy="56" r="13" fill="#27272A" stroke="#F59E0B" stroke-width="2" />
        <line x1="70" y1="45" x2="70" y2="53" stroke="#FBBF24" stroke-width="2" stroke-linecap="round" />
      </template>
      <template v-else>
        <!-- 2026 White Push-Fit Collet + Blue C-Lock Clip -->
        <rect x="16" y="26" width="44" height="40" rx="6" fill="#F8FAFC" stroke="#64748B" stroke-width="1.5" />
        <rect x="60" y="31" width="10" height="30" rx="2" fill="#E2E8F0" stroke="#64748B" stroke-width="1.3" />
        <rect x="70" y="25" width="8" height="42" rx="2.5" fill="#2563EB" stroke="#1D4ED8" stroke-width="1.3" />
        <rect x="78" y="34" width="46" height="24" rx="3" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.5" />
        <line x1="78" y1="34" x2="78" y2="58" stroke="#10B981" stroke-width="2.5" />
      </template>
    </svg>

    <!-- UNBOXING PART TECHNICAL ILLUSTRATIONS -->
    <svg
      v-else
      viewBox="0 0 160 108"
      class="w-full h-full"
      fill="none"
    >
      <!-- 01 Main Unit / Host -->
      <template v-if="partKind === 'host_heater'">
        <path d="M62 24 V19 Q62 15 67 15 H93 Q98 15 98 19 V24" stroke="#3F3F46" stroke-width="3.5" stroke-linecap="round" />
        <rect x="36" y="24" width="88" height="58" rx="9" fill="#27272A" stroke="#52525B" stroke-width="1.5" />
        <rect x="36" y="35" width="88" height="5" fill="#F59E0B" />
        <circle cx="60" cy="58" r="13" fill="#18181B" stroke="#71717A" stroke-width="1.4" />
        <rect x="86" y="46" width="26" height="24" rx="4" fill="#18181B" stroke="#52525B" />
        <circle cx="99" cy="60" r="5" fill="#27272A" stroke="#F59E0B" stroke-width="1.5" />
        <rect x="48" y="82" width="12" height="7" rx="1.5" fill="#71717A" />
        <rect x="100" y="82" width="12" height="7" rx="1.5" fill="#71717A" />
      </template>

      <template v-else-if="partKind === 'host_ro'">
        <rect x="48" y="14" width="64" height="80" rx="9" fill="#FFFFFF" stroke="#64748B" stroke-width="1.6" />
        <rect x="57" y="22" width="46" height="20" rx="4" fill="#0F172A" />
        <circle cx="69" cy="32" r="3" fill="#10B981" />
        <circle cx="80" cy="32" r="3" fill="#38BDF8" />
        <rect x="57" y="48" width="20" height="38" rx="4" fill="#F1F5F9" stroke="#94A3B8" stroke-width="1.3" />
        <rect x="83" y="48" width="20" height="38" rx="4" fill="#F1F5F9" stroke="#94A3B8" stroke-width="1.3" />
      </template>

      <!-- 02 PE Water Tube Coil -->
      <template v-else-if="partKind === 'tube'">
        <ellipse cx="80" cy="54" rx="42" ry="28" stroke="#CBD5E1" stroke-width="9" />
        <ellipse cx="80" cy="54" rx="42" ry="28" stroke="#FFFFFF" stroke-width="5" />
        <ellipse cx="80" cy="54" rx="31" ry="19" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="4 3" />
        <path d="M114 38 L134 26" stroke="#64748B" stroke-width="7" stroke-linecap="round" />
        <path d="M114 38 L134 26" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" />
      </template>

      <!-- 03 Blue C-Lock Clips -->
      <template v-else-if="partKind === 'clip'">
        <g transform="translate(34, 24)">
          <path d="M28 8 A20 20 0 1 0 28 44" stroke="#2563EB" stroke-width="9" stroke-linecap="round" />
          <path d="M28 8 A20 20 0 1 0 28 44" stroke="#60A5FA" stroke-width="3" stroke-linecap="round" />
          <rect x="0" y="21" width="9" height="10" rx="2" fill="#1D4ED8" />
        </g>
        <g transform="translate(82, 34)">
          <path d="M26 6 A18 18 0 1 0 26 40" stroke="#1D4ED8" stroke-width="8" stroke-linecap="round" />
          <path d="M26 6 A18 18 0 1 0 26 40" stroke="#93C5FD" stroke-width="2.5" stroke-linecap="round" />
          <rect x="0" y="18" width="8" height="9" rx="2" fill="#1E40AF" />
        </g>
      </template>

      <!-- 04 Brass 3-Way Feed Ball Valve -->
      <template v-else-if="partKind === 'valve'">
        <rect x="32" y="46" width="96" height="22" rx="3" fill="#D97706" stroke="#92400E" stroke-width="1.5" />
        <rect x="68" y="34" width="24" height="24" rx="3" fill="#F59E0B" stroke="#92400E" stroke-width="1.5" />
        <!-- Blue Quarter-Turn Lever -->
        <rect x="74" y="18" width="38" height="12" rx="4" fill="#2563EB" stroke="#1E40AF" stroke-width="1.4" />
        <circle cx="80" cy="24" r="3" fill="#EFF6FF" />
        <!-- Male/Female Threads -->
        <line x1="38" y1="46" x2="38" y2="68" stroke="#FEF3C7" stroke-width="2" />
        <line x1="44" y1="46" x2="44" y2="68" stroke="#FEF3C7" stroke-width="2" />
        <line x1="116" y1="46" x2="116" y2="68" stroke="#FEF3C7" stroke-width="2" />
        <line x1="122" y1="46" x2="122" y2="68" stroke="#FEF3C7" stroke-width="2" />
      </template>

      <!-- 05 Fuel Hose + Stainless Worm Clamps -->
      <template v-else-if="partKind === 'clamp'">
        <path d="M26 62 Q54 28 86 54 T136 42" stroke="#38BDF8" stroke-width="8" stroke-linecap="round" stroke-opacity="0.45" />
        <path d="M26 62 Q54 28 86 54 T136 42" stroke="#0284C7" stroke-width="1.5" stroke-linecap="round" stroke-dasharray="4 3" />
        <!-- Stainless Worm Clamp Ring 1 -->
        <circle cx="62" cy="56" r="17" stroke="#64748B" stroke-width="6" fill="#F8FAFC" />
        <circle cx="62" cy="56" r="17" stroke="#E2E8F0" stroke-width="2.5" stroke-dasharray="3 2" fill="none" />
        <rect x="54" y="33" width="16" height="8" rx="2" fill="#475569" />
        <!-- Stainless Worm Clamp Ring 2 -->
        <circle cx="106" cy="56" r="15" stroke="#64748B" stroke-width="5.5" fill="#F8FAFC" />
        <rect x="99" y="35" width="14" height="7" rx="2" fill="#475569" />
      </template>

      <!-- 06 Ceramic Glow Plug Kit -->
      <template v-else-if="partKind === 'glow'">
        <!-- Ceramic Tip + Hex Brass Body + Insulated Lead -->
        <rect x="26" y="49" width="28" height="10" rx="5" fill="#F8FAFC" stroke="#94A3B8" stroke-width="1.5" />
        <rect x="54" y="44" width="38" height="20" rx="3" fill="#D97706" stroke="#92400E" stroke-width="1.5" />
        <line x1="64" y1="44" x2="64" y2="64" stroke="#FDE68A" stroke-width="2" />
        <line x1="70" y1="44" x2="70" y2="64" stroke="#FDE68A" stroke-width="2" />
        <rect x="92" y="47" width="22" height="14" rx="2" fill="#3F3F46" />
        <path d="M114 54 C128 54 126 34 138 30" stroke="#DC2626" stroke-width="4" stroke-linecap="round" />
      </template>

      <!-- Generic Spare / Hardware Part -->
      <template v-else>
        <rect x="44" y="24" width="72" height="60" rx="10" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.6" />
        <circle cx="80" cy="54" r="14" fill="#EFF6FF" stroke="#3B82F6" stroke-width="1.8" />
        <circle cx="80" cy="54" r="4" fill="#2563EB" />
      </template>
    </svg>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Package } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    mode?: 'hero' | 'batch' | 'part'
    shortCode?: string
    imgUrl?: string
    alt?: string
  }>(),
  {
    mode: 'part',
    shortCode: '',
    imgUrl: '',
    alt: '',
  },
)

const BUILTIN_PLACEHOLDERS = [
  'part_host.webp',
  'part_tube.webp',
  'part_clip.webp',
  'part_valve.webp',
  'part_clamp.webp',
  'part_glow.webp',
  'ro_batch_clip.webp',
  'ro_batch_screw.webp',
  'h1_batch_std.webp',
]

const assetKey = computed(() => (props.imgUrl || '').toLowerCase())
const isBuiltin = computed(() => BUILTIN_PLACEHOLDERS.some(p => assetKey.value === '/cdn/' + p))
const isCustomPhoto = computed(() => Boolean(props.imgUrl && !isBuiltin.value))

const heroType = computed(() => {
  const code = props.shortCode.toLowerCase()
  if (code.includes('ro') || assetKey.value.includes('ro_')) return 'ro'
  if (code.includes('h1') || code.includes('heat') || assetKey.value.includes('h1_')) return 'heater'
  return 'generic'
})

const partKind = computed(() => {
  const u = assetKey.value
  if (u.includes('part_host')) {
    return heroType.value === 'heater' ? 'host_heater' : 'host_ro'
  }
  if (u.includes('part_tube')) return 'tube'
  if (u.includes('part_clip')) return 'clip'
  if (u.includes('part_valve')) return 'valve'
  if (u.includes('part_clamp')) return 'clamp'
  if (u.includes('part_glow')) return 'glow'
  return 'generic'
})

const containerClass = computed(() => {
  if (props.mode === 'hero') return 'bg-gradient-to-br from-slate-50 via-white to-stone-100/80'
  return 'bg-gradient-to-b from-slate-50 to-stone-100/90'
})
</script>
