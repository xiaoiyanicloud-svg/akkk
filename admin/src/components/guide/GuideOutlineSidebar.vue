<template>
  <aside
    :class="
      drawerMode
        ? 'flex w-full bg-white flex-col flex-1 min-h-0'
        : 'hidden md:flex w-[196px] min-[1080px]:w-[216px] shrink-0 bg-white border-r border-[#E5E7EB] flex-col h-full min-h-0'
    "
  >
    <!-- Exclusive Accordion 4-Group Outline -->
    <div class="flex-1 min-h-0 overflow-y-auto ak-scroll px-2 py-2.5 space-y-1">
      <button
        type="button"
        class="w-full flex items-center justify-between gap-2 px-2 py-2.5 rounded-lg text-left text-xs font-semibold cursor-pointer"
        :class="selection.kind === 'unboxing' ? 'bg-[#111827] text-white' : 'text-[#374151] hover:bg-[#F5F6F8]'"
        @click="$emit('select', { kind: 'unboxing' })"
      >
        <span>开箱点检</span>
        <span class="text-[11px] opacity-70">{{ content.unboxing_items?.length || 0 }}</span>
      </button>
      <section v-for="group in stepGroups" :key="group.scene" class="rounded-lg">
        <button
          type="button"
          class="w-full flex items-center gap-1.5 px-2 py-2.5 rounded-lg text-left text-xs font-semibold text-[#374151] hover:bg-[#F5F6F8] cursor-pointer"
          :aria-expanded="openGroup === group.scene"
          @click="toggleGroup(group.scene)"
        >
          <ChevronRight class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0 transition-transform" :class="{ 'rotate-90': openGroup === group.scene }" />
          <span class="flex-1">{{ group.label }}</span>
          <span class="text-[11px] text-[#6B7280] tabular-nums">{{ group.items.length }}</span>
        </button>

        <div v-if="openGroup === group.scene" class="mt-0.5 pl-1 space-y-0.5">
          <div
            v-for="({ step: st, index: idx }, position) in group.items"
            :key="st.step_id || idx"
            class="group flex items-center gap-1.5 rounded-lg px-2 py-2 transition"
            :class="isSelected('step', idx) ? 'bg-[#111827] text-white' : 'hover:bg-[#F5F6F8] text-[#111827]'"
          >
            <button
              type="button"
              @click="$emit('select', { kind: 'step', index: idx })"
              class="flex-1 min-w-0 flex items-start gap-2 text-left cursor-pointer"
            >
              <span
                class="ak-num text-[11px] font-semibold mt-0.5 shrink-0 tabular-nums"
                :class="isSelected('step', idx) ? 'text-white/75' : 'text-[#9CA3AF]'"
              >
                {{ String(position + 1).padStart(2, '0') }}
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[12.5px] font-medium truncate leading-snug">
                  {{ st.title?.zh || st.title?.en || `步骤 ${position + 1}` }}
                </div>
                <div
                  v-if="st.photo_check?.enabled"
                  class="text-[11px] truncate mt-0.5"
                  :class="isSelected('step', idx) ? 'text-white/65' : 'text-[#9CA3AF]'"
                >
                  {{ st.photo_check?.enabled ? '已启用拍照核验' : '' }}
                </div>
              </div>
            </button>

            <div
              class="flex items-center gap-0.5 shrink-0 transition-opacity"
              :class="isSelected('step', idx) ? 'opacity-100' : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100'"
            >
              <button
                type="button"
                class="w-5 h-6 flex items-center justify-center rounded cursor-pointer"
                :class="
                  isSelected('step', idx)
                    ? 'text-gray-300 hover:text-white'
                    : 'text-[#6B7280] hover:text-[#2563EB]'
                "
                title="复制当前步骤"
                @click.stop="$emit('duplicate-step', idx)"
              >
                <Copy class="w-3 h-3" />
              </button>
              <div class="flex flex-col">
                <button
                  type="button"
                  :disabled="position === 0"
                  @click.stop="$emit('move-step', { index: idx, target: group.items[position - 1].index })"
                  class="w-4 h-3.5 flex items-center justify-center rounded cursor-pointer disabled:cursor-default"
                  :class="
                    isSelected('step', idx)
                      ? 'text-gray-300 hover:text-white disabled:text-gray-600 disabled:opacity-35'
                      : 'text-[#6B7280] hover:text-[#111827] disabled:opacity-20'
                  "
                  title="上移"
                >
                  <ArrowUp class="w-2.5 h-2.5" />
                </button>
                <button
                  type="button"
                  :disabled="position === group.items.length - 1"
                  @click.stop="$emit('move-step', { index: idx, target: group.items[position + 1].index })"
                  class="w-4 h-3.5 flex items-center justify-center rounded cursor-pointer disabled:cursor-default"
                  :class="
                    isSelected('step', idx)
                      ? 'text-gray-300 hover:text-white disabled:text-gray-600 disabled:opacity-35'
                      : 'text-[#6B7280] hover:text-[#111827] disabled:opacity-20'
                  "
                  title="下移"
                >
                  <ArrowDown class="w-2.5 h-2.5" />
                </button>
              </div>
            </div>
          </div>

          <button
            type="button"
            @click="$emit('add-step', group.scene)"
            class="w-full px-2 py-1.5 rounded-lg text-[11px] font-medium text-[#6B7280] hover:text-[#2563EB] hover:bg-[#F5F6F8] flex items-center gap-1.5 transition cursor-pointer"
          >
            <Plus class="w-3 h-3" />
            <span>{{ group.addLabel }}</span>
          </button>
        </div>
      </section>

      <!-- Group 2: Fault Cards -->
      <section class="rounded-lg">
        <button
          type="button"
          class="w-full flex items-center gap-1.5 px-2 py-2.5 rounded-lg text-left text-xs font-semibold text-[#374151] hover:bg-[#F5F6F8] cursor-pointer"
          :aria-expanded="openGroup === 'fault'"
          @click="toggleGroup('fault')"
        >
          <ChevronRight class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0 transition-transform" :class="{ 'rotate-90': openGroup === 'fault' }" />
          <span class="flex-1">故障排查</span>
          <span class="text-[11px] text-[#6B7280] tabular-nums">{{ faults.length }}</span>
        </button>

        <div v-if="openGroup === 'fault'" class="mt-0.5 pl-1 space-y-0.5">
          <div
            v-for="(fc, idx) in faults"
            :key="fc.fault_id || idx"
            class="group flex items-center gap-1 rounded-lg px-2 py-2 transition"
            :class="isSelected('fault', idx) ? 'bg-[#111827] text-white' : 'hover:bg-[#F5F6F8] text-[#111827]'"
          >
            <button
              type="button"
              class="flex-1 min-w-0 flex items-start gap-2 text-left cursor-pointer"
              @click="$emit('select', { kind: 'fault', index: idx })"
            >
              <span
                class="w-1.5 h-1.5 rounded-full mt-1.5 shrink-0"
                :class="ledDotClass(fc.led_anim_type)"
              />
              <div class="min-w-0 flex-1">
                <div class="text-[12.5px] font-medium truncate leading-snug">
                  {{ fc.symptom_title?.zh || fc.symptom_title?.en || '未命名故障' }}
                </div>
                <div
                  class="ak-num text-[11px] truncate mt-0.5"
                  :class="isSelected('fault', idx) ? 'text-white/65' : 'text-[#9CA3AF]'"
                >
                  {{ fc.error_code || 'ERR' }}
                </div>
              </div>
            </button>
            <button
              type="button"
              title="复制当前故障卡"
              class="w-5 h-6 shrink-0 flex items-center justify-center rounded cursor-pointer transition-opacity"
              :class="
                isSelected('fault', idx)
                  ? 'opacity-100 text-gray-300 hover:text-white'
                  : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 text-[#6B7280] hover:text-[#2563EB]'
              "
              @click.stop="$emit('duplicate-fault', idx)"
            >
              <Copy class="w-3 h-3" />
            </button>
          </div>

          <button
            type="button"
            @click="$emit('add-fault')"
            class="w-full px-2 py-1.5 rounded-lg text-[11px] font-medium text-[#6B7280] hover:text-[#2563EB] hover:bg-[#F5F6F8] flex items-center gap-1.5 transition cursor-pointer"
          >
            <Plus class="w-3 h-3" />
            <span>新增排查卡</span>
          </button>
        </div>
      </section>

      <!-- Group 3: OEM Spares & Consumables -->
      <section class="rounded-lg">
        <button
          type="button"
          class="w-full flex items-center gap-1.5 px-2 py-2.5 rounded-lg text-left text-xs font-semibold text-[#374151] hover:bg-[#F5F6F8] cursor-pointer"
          :aria-expanded="openGroup === 'spare'"
          @click="toggleGroup('spare')"
        >
          <ChevronRight class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0 transition-transform" :class="{ 'rotate-90': openGroup === 'spare' }" />
          <span class="flex-1">配件与耗材</span>
          <span class="text-[11px] text-[#6B7280] tabular-nums">{{ spares.length }}</span>
        </button>

        <div v-if="openGroup === 'spare'" class="mt-0.5 pl-1 space-y-0.5">
          <button
            v-for="(sp, idx) in spares"
            :key="sp.sku || idx"
            type="button"
            @click="$emit('select', { kind: 'spare', index: idx })"
            class="w-full rounded-lg px-2 py-2 flex items-start gap-2 text-left transition cursor-pointer"
            :class="isSelected('spare', idx) ? 'bg-[#111827] text-white' : 'hover:bg-[#F5F6F8] text-[#111827]'"
          >
            <span
              class="w-1.5 h-1.5 rounded-full mt-1.5 shrink-0"
              :class="sp.allow_free_claim !== false ? 'bg-[#2563EB]' : 'bg-[#D1D5DB]'"
            />
            <div class="min-w-0 flex-1">
              <div class="text-[12.5px] font-medium truncate leading-snug">
                {{ sp.name_i18n?.zh || sp.name_i18n?.en || sp.sku }}
              </div>
              <div
                class="text-[11px] truncate mt-0.5"
                :class="isSelected('spare', idx) ? 'text-white/65' : 'text-[#9CA3AF]'"
              >
                <span class="font-mono">{{ sp.sku }}</span>{{ sp.allow_free_claim !== false ? ' · 免费补件' : '' }}
              </div>
            </div>
          </button>

          <button
            type="button"
            @click="$emit('add-spare')"
            class="w-full px-2 py-1.5 rounded-lg text-[11px] font-medium text-[#6B7280] hover:text-[#2563EB] hover:bg-[#F5F6F8] flex items-center gap-1.5 transition cursor-pointer"
          >
            <Plus class="w-3 h-3" />
            <span>新增配件</span>
          </button>
        </div>
      </section>

      <!-- Group 4: After-sales & Stop-Loss Settings -->
      <section class="rounded-lg">
        <button
          type="button"
          @click="$emit('select', { kind: 'settings' })"
          class="w-full flex items-center justify-between gap-1 px-2 py-2 rounded-lg transition cursor-pointer text-left"
          :class="selection.kind === 'settings' ? 'bg-[#111827] text-white' : 'hover:bg-[#F5F6F8] text-[#374151]'"
        >
          <div class="flex items-center gap-1.5 min-w-0">
            <span class="text-xs font-semibold truncate">服务信息</span>
          </div>
          <SlidersHorizontal
            class="w-3.5 h-3.5 shrink-0"
            :class="selection.kind === 'settings' ? 'text-white/75' : 'text-[#9CA3AF]'"
          />
        </button>
      </section>
    </div>

  </aside>
</template>

<script setup lang="ts">
import { ArrowDown, ArrowUp, ChevronRight, Copy, Plus, SlidersHorizontal } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { stepScene, type OutlineSelection, type StepScene } from './types'

const props = defineProps<{
  content: Record<string, any>
  spares: any[]
  selection: OutlineSelection
  drawerMode?: boolean
}>()

const emit = defineEmits<{
  (e: 'select', selection: OutlineSelection): void
  (e: 'add-step', scene: StepScene): void
  (e: 'duplicate-step', index: number): void
  (e: 'move-step', payload: { index: number; target: number }): void
  (e: 'add-fault'): void
  (e: 'duplicate-fault', index: number): void
  (e: 'add-spare'): void
}>()

const stepSections = [
  { scene: 'unboxing_install', label: '安装步骤', addLabel: '新增安装步骤' },
  { scene: 'daily_operation', label: '保养与复位', addLabel: '新增保养步骤' },
] as const

const openGroup = ref<StepScene | 'fault' | 'spare' | null>(null)
const steps = computed<any[]>(() => props.content.steps || [])
const faults = computed<any[]>(() => props.content.fault_cards || [])
const stepGroups = computed(() =>
  stepSections.map((section) => ({
    ...section,
    items: steps.value
      .map((step, index) => ({ step, index }))
      .filter(({ step }) => stepScene(step) === section.scene),
  })),
)

watch(
  () => [props.selection.kind, 'index' in props.selection ? props.selection.index : -1,
    props.selection.kind === 'step' ? (props.selection.index < 0 ? props.selection.emptyScene || 'unboxing_install' : stepScene(steps.value[props.selection.index])) : null] as const,
  ([kind, , scene]) => {
    openGroup.value = kind === 'step' ? scene : kind === 'fault' || kind === 'spare' ? kind : null
  },
  { immediate: true },
)

function toggleGroup(group: StepScene | 'fault' | 'spare') {
  openGroup.value = openGroup.value === group ? null : group
}

function isSelected(kind: 'step' | 'fault' | 'spare', idx: number): boolean {
  return props.selection.kind === kind && props.selection.index === idx
}

function ledDotClass(animType: string): string {
  if (animType === 'red_fast_blink_3') return 'ak-led-fast-3'
  if (animType === 'red_green_alt') return 'ak-led-alt'
  return 'ak-led-solid'
}
</script>
