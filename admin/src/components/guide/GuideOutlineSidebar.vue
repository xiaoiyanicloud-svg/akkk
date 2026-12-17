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
      <!-- Group 1: Installation & Care Steps -->
      <section class="rounded-lg">
        <div
          class="flex items-center justify-between gap-1 px-2 py-2 rounded-lg hover:bg-[#F5F6F8] transition cursor-pointer select-none"
          @click="toggleGroup('step')"
        >
          <div class="flex items-center gap-1.5 min-w-0">
            <ChevronRight
              class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0 transition-transform duration-150"
              :class="openGroup === 'step' ? 'rotate-90 text-[#111827]' : ''"
            />
            <span
              class="text-xs font-semibold truncate"
              :class="openGroup === 'step' ? 'text-[#111827]' : 'text-[#374151]'"
            >
              安装与保养步骤
            </span>
          </div>

          <div class="flex items-center gap-1.5 shrink-0">
            <span class="text-[11px] text-[#9CA3AF] tabular-nums">{{ steps.length }}</span>
            <button
              v-if="openGroup === 'step'"
              type="button"
              @click.stop="$emit('add-step')"
              class="w-5 h-5 rounded hover:bg-white text-[#6B7280] hover:text-[#2563EB] flex items-center justify-center cursor-pointer"
              title="新增步骤"
            >
              <Plus class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div v-if="openGroup === 'step'" class="mt-0.5 pl-1 space-y-0.5">
          <div
            v-for="(st, idx) in steps"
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
                class="font-mono text-[11px] font-semibold mt-0.5 shrink-0 tabular-nums"
                :class="isSelected('step', idx) ? 'text-white/75' : 'text-[#9CA3AF]'"
              >
                {{ String(idx + 1).padStart(2, '0') }}
              </span>
              <div class="min-w-0 flex-1">
                <div class="text-[12.5px] font-medium truncate leading-snug">
                  {{ st.title?.zh || st.title?.en || `步骤 ${idx + 1}` }}
                </div>
                <div
                  class="text-[11px] truncate mt-0.5"
                  :class="isSelected('step', idx) ? 'text-white/65' : 'text-[#9CA3AF]'"
                >
                  {{ st.scene === 'daily_operation' ? '日常保养' : '开箱安装' }}{{ st.photo_check?.enabled ? ' · 拍照核验' : '' }}
                </div>
              </div>
            </button>

            <div
              class="flex items-center gap-0.5 shrink-0 transition-opacity"
              :class="isSelected('step', idx) ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'"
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
                  :disabled="idx === 0"
                  @click.stop="$emit('move-step', { index: idx, delta: -1 })"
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
                  :disabled="idx === steps.length - 1"
                  @click.stop="$emit('move-step', { index: idx, delta: 1 })"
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
            @click="$emit('add-step')"
            class="w-full px-2 py-1.5 rounded-lg text-[11px] font-medium text-[#6B7280] hover:text-[#2563EB] hover:bg-[#F5F6F8] flex items-center gap-1.5 transition cursor-pointer"
          >
            <Plus class="w-3 h-3" />
            <span>新增步骤</span>
          </button>
        </div>
      </section>

      <!-- Group 2: Fault Cards -->
      <section class="rounded-lg">
        <div
          class="flex items-center justify-between gap-1 px-2 py-2 rounded-lg hover:bg-[#F5F6F8] transition cursor-pointer select-none"
          @click="toggleGroup('fault')"
        >
          <div class="flex items-center gap-1.5 min-w-0">
            <ChevronRight
              class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0 transition-transform duration-150"
              :class="openGroup === 'fault' ? 'rotate-90 text-[#111827]' : ''"
            />
            <span
              class="text-xs font-semibold truncate"
              :class="openGroup === 'fault' ? 'text-[#111827]' : 'text-[#374151]'"
            >
              故障排查卡
            </span>
          </div>

          <div class="flex items-center gap-1.5 shrink-0">
            <span class="text-[11px] text-[#9CA3AF] tabular-nums">{{ faults.length }}</span>
            <button
              v-if="openGroup === 'fault'"
              type="button"
              @click.stop="$emit('add-fault')"
              class="w-5 h-5 rounded hover:bg-white text-[#6B7280] hover:text-[#2563EB] flex items-center justify-center cursor-pointer"
              title="新增排查卡"
            >
              <Plus class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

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
                  class="font-mono text-[11px] truncate mt-0.5"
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
                  : 'opacity-0 group-hover:opacity-100 text-[#6B7280] hover:text-[#2563EB]'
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
        <div
          class="flex items-center justify-between gap-1 px-2 py-2 rounded-lg hover:bg-[#F5F6F8] transition cursor-pointer select-none"
          @click="toggleGroup('spare')"
        >
          <div class="flex items-center gap-1.5 min-w-0">
            <ChevronRight
              class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0 transition-transform duration-150"
              :class="openGroup === 'spare' ? 'rotate-90 text-[#111827]' : ''"
            />
            <span
              class="text-xs font-semibold truncate"
              :class="openGroup === 'spare' ? 'text-[#111827]' : 'text-[#374151]'"
            >
              原厂配件与耗材
            </span>
          </div>

          <div class="flex items-center gap-1.5 shrink-0">
            <span class="text-[11px] text-[#9CA3AF] tabular-nums">{{ spares.length }}</span>
            <button
              v-if="openGroup === 'spare'"
              type="button"
              @click.stop="$emit('add-spare')"
              class="w-5 h-5 rounded hover:bg-white text-[#6B7280] hover:text-[#2563EB] flex items-center justify-center cursor-pointer"
              title="新增配件"
            >
              <Plus class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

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
          @click="openSettingsGroup"
          class="w-full flex items-center justify-between gap-1 px-2 py-2 rounded-lg transition cursor-pointer text-left"
          :class="selection.kind === 'settings' ? 'bg-[#111827] text-white' : 'hover:bg-[#F5F6F8] text-[#374151]'"
        >
          <div class="flex items-center gap-1.5 min-w-0">
            <ChevronRight
              class="w-3.5 h-3.5 shrink-0 transition-transform duration-150"
              :class="
                selection.kind === 'settings'
                  ? 'rotate-90 text-white'
                  : openGroup === 'settings'
                    ? 'rotate-90 text-[#111827]'
                    : 'text-[#9CA3AF]'
              "
            />
            <span class="text-xs font-semibold truncate">售后专线与止损设置</span>
          </div>
          <SlidersHorizontal
            class="w-3.5 h-3.5 shrink-0"
            :class="selection.kind === 'settings' ? 'text-white/75' : 'text-[#9CA3AF]'"
          />
        </button>
      </section>
    </div>

    <!-- Bottom Activated AI Stop-Loss Audit Card -->
    <div class="shrink-0 p-2 border-t border-[#EAECF0] bg-[#FAFBFD]">
      <slot name="footer">
        <!-- 5/5 All Passed: Minimal Green-Dot Status Card -->
        <div
          v-if="passedCount === auditChecks.length"
          class="rounded-lg border border-[#A7F3D0] bg-[#ECFDF5]/80 px-2.5 py-2 flex items-center justify-between gap-2"
        >
          <div class="flex items-center gap-1.5 min-w-0">
            <span class="w-2 h-2 rounded-full bg-[#10B981] shrink-0" />
            <span class="text-[11px] font-semibold text-[#047857] truncate">防退货配置已达标</span>
          </div>
          <span class="font-mono text-[10px] font-bold text-[#047857] tabular-nums shrink-0">
            {{ passedCount }}/{{ auditChecks.length }}
          </span>
        </div>

        <!-- < 5/5: Compact Progress & Failed Item Quick-Fix Actions -->
        <div v-else class="rounded-lg border border-[#EAECF0] bg-white p-2.5 space-y-2">
          <div class="flex items-center justify-between gap-1.5">
            <span class="text-[11px] font-semibold text-[#111827] inline-flex items-center gap-1">
              <ShieldAlert class="w-3.5 h-3.5 text-[#D97706]" />
              <span>AI 止损体检</span>
            </span>
            <span class="font-mono text-[10px] font-semibold text-[#6B7280] tabular-nums">
              {{ passedCount }}/{{ auditChecks.length }} 已达标
            </span>
          </div>

          <div class="h-1 w-full rounded-full bg-[#F3F4F6] overflow-hidden">
            <div
              class="h-full bg-[#2563EB] transition-all duration-200"
              :style="{ width: `${Math.round((passedCount / auditChecks.length) * 100)}%` }"
            />
          </div>

          <div class="space-y-1 max-h-[124px] overflow-y-auto ak-scroll">
            <div
              v-for="item in failedChecks"
              :key="item.key"
              class="flex items-center justify-between gap-1.5 text-[11px]"
            >
              <span class="text-[#374151] truncate" :title="item.label">• {{ item.label }}</span>
              <button
                type="button"
                @click="$emit('audit-action', item.action)"
                class="shrink-0 text-[10px] font-semibold text-[#2563EB] hover:underline cursor-pointer"
              >
                {{ item.cta }}
              </button>
            </div>
          </div>
        </div>
      </slot>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { ArrowDown, ArrowUp, ChevronRight, Copy, Plus, ShieldAlert, SlidersHorizontal } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import type { CommercialFormState, OutlineSelection } from './types'

export type AuditActionType =
  | 'enable_photo_check'
  | 'add_fault'
  | 'fix_unlinked_fault'
  | 'config_contact'
  | 'recommend_spares'
  | 'translate_en'

const props = defineProps<{
  content: Record<string, any>
  spares: any[]
  commercialForm: CommercialFormState
  crossBorderMode: boolean
  selection: OutlineSelection
  drawerMode?: boolean
}>()

const emit = defineEmits<{
  (e: 'select', selection: OutlineSelection): void
  (e: 'add-step'): void
  (e: 'duplicate-step', index: number): void
  (e: 'move-step', payload: { index: number; delta: number }): void
  (e: 'add-fault'): void
  (e: 'duplicate-fault', index: number): void
  (e: 'add-spare'): void
  (e: 'audit-action', action: AuditActionType): void
}>()

const openGroup = ref<'step' | 'fault' | 'spare' | 'settings'>('step')

watch(
  () => props.selection.kind,
  (kind) => {
    openGroup.value = kind
  },
  { immediate: true },
)

const steps = computed<any[]>(() => props.content?.steps || [])
const faults = computed<any[]>(() => props.content?.fault_cards || [])

function toggleGroup(group: 'step' | 'fault' | 'spare') {
  openGroup.value = group
}

function openSettingsGroup() {
  openGroup.value = 'settings'
  emit('select', { kind: 'settings' })
}

function isSelected(kind: 'step' | 'fault' | 'spare', idx: number): boolean {
  return props.selection.kind === kind && props.selection.index === idx
}

function ledDotClass(animType: string): string {
  if (animType === 'red_fast_blink_3') return 'ak-led-fast-3'
  if (animType === 'red_green_alt') return 'ak-led-alt'
  return 'ak-led-solid'
}

const auditChecks = computed<Array<{ key: string; label: string; ok: boolean; action: AuditActionType; cta: string }>>(() => {
  const stList = steps.value
  const fcList = faults.value
  const spList = props.commercialForm?.spares || props.spares || []
  const ec = props.commercialForm?.emergency_contact

  const hasPhotoCheck = stList.some((s) => s.scene !== 'daily_operation' && Boolean(s.photo_check?.enabled))
  const faultsLinked =
    fcList.length > 0 && fcList.every((f) => Boolean(f.fix_steps_ref?.[0] || f.fallback_spare_sku))
  const hasContact = props.crossBorderMode
    ? Boolean(ec?.email?.trim())
    : Boolean(ec?.phone?.trim())
  const hasFreeSpare = spList.some((sp) => sp.allow_free_claim !== false)
  const enComplete =
    !props.crossBorderMode ||
    (stList.every((s) => Boolean(s.title?.en?.trim() && s.instruction?.en?.trim())) &&
      fcList.every((f) => Boolean(f.symptom_title?.en?.trim())))

  return [
    {
      key: 'photo_check',
      label: '开启关键步拍照核验',
      ok: hasPhotoCheck,
      action: 'enable_photo_check',
      cta: '去开启',
    },
    {
      key: 'fault_links',
      label: fcList.length ? '故障卡关联步骤/配件' : '至少配置1张故障卡',
      ok: faultsLinked,
      action: fcList.length ? 'fix_unlinked_fault' : 'add_fault',
      cta: fcList.length ? '去补全' : '去添加',
    },
    {
      key: 'contact',
      label: props.crossBorderMode ? '填写跨境售后邮箱' : '填写官方紧急电话',
      ok: hasContact,
      action: 'config_contact',
      cta: '去配置',
    },
    {
      key: 'free_spare',
      label: '配1个免费补件小件',
      ok: hasFreeSpare,
      action: 'recommend_spares',
      cta: 'AI推荐',
    },
    {
      key: 'cross_border_en',
      label: '跨境英文内容完整',
      ok: enComplete,
      action: 'translate_en',
      cta: '去英译',
    },
  ]
})

const failedChecks = computed(() => auditChecks.value.filter((c) => !c.ok))
const passedCount = computed(() => auditChecks.value.length - failedChecks.value.length)
</script>
