<template>
  <div class="claim-lookup" :aria-label="gText('服务单进度查询', 'Claim status lookup')">
    <div v-if="result" class="status-panel" role="status">
      <div class="status-head">
        <div class="status-title">
          <GuideIcon name="check" :size="15" />
          <strong>{{ gText('我的服务单 · ', 'My Claim · ') }}<bdi class="code-text">{{ result.code }}</bdi></strong>
        </div>
        <span class="status-badge" :class="result.status === 'VERIFIED' ? 'done' : 'pending'">
          {{ result.status === 'VERIFIED' ? gText('店铺已登记处理', 'Processed by Store') : gText('等待店铺核实', 'Awaiting Verification') }}
        </span>
      </div>

      <p v-if="result.partName" class="detail-line">
        {{ gText('核实物品：', 'Item: ') }}{{ result.partName }}
      </p>
      <p v-if="result.remark" class="detail-line">
        {{ gText('备注/单号：', 'Note / Tracking: ') }}{{ result.remark }}
      </p>
      <p class="status-desc">
        {{
          result.status === 'VERIFIED'
            ? gText('店铺已登记处理，具体寄送或后续进展请在原购买订单内确认。', 'Marked processed by the store. Check your original order for shipping updates.')
            : gText('请回原购买订单联系卖家，报出口令即可快速核对。', 'Message the seller via your original order and share this code.')
        }}
      </p>

      <div class="status-actions">
        <button type="button" class="link-btn" :disabled="loading" @click="query(result.code)">
          {{ loading ? gText('正在刷新…', 'Refreshing…') : gText('刷新进度', 'Refresh') }}
        </button>
        <button type="button" class="link-btn muted" :disabled="loading" @click="openOther">
          {{ gText('查其他口令', 'Check another') }}
        </button>
      </div>
    </div>

    <button
      v-else-if="!expanded"
      type="button"
      class="menu-row"
      @click="expanded = true"
    >
      <span class="row-icon"><GuideIcon name="search" :size="18" /></span>
      <span class="row-text">
        <strong>{{ gText('查询 4 位服务口令进度', 'Check 4-Digit Claim Code') }}</strong>
      </span>
      <GuideIcon name="next" :size="15" />
    </button>

    <form v-else class="lookup-form" @submit.prevent="submit">
      <div class="form-head">
        <label :for="inputId">{{ gText('查询 4 位服务口令进度', 'Check 4-Digit Claim Code') }}</label>
        <button v-if="!savedCode" type="button" class="link-btn muted" @click="closeForm">{{ gText('收起', 'Hide') }}</button>
      </div>
      <div class="input-row">
        <input
          :id="inputId"
          v-model="codeInput"
          type="text"
          inputmode="text"
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          maxlength="8"
          :placeholder="gText('例如 A309', 'e.g. A309')"
          :disabled="loading"
          @input="onInput"
        />
        <button type="submit" class="query-btn" :disabled="loading || !normalizedInput">
          {{ loading ? gText('查询中', 'Checking') : gText('查询', 'Check') }}
        </button>
      </div>
      <p v-if="errorMsg" class="error-text" role="alert">{{ errorMsg }}</p>
      <p class="hint-text">{{ gText('仅凭 4 位口令只返回处理状态，不展示个人信息。', 'Only status is returned for a 4-digit code — no personal info shown.') }}</p>
    </form>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId } from 'vue'
import GuideIcon from '@shared/task-runner/GuideIcon.vue'
import { gText as rawGText } from '@shared/task-runner/guideI18n'
import type { SharedTaskSnapshot } from '@shared/task-runner/taskRunnerModel'
import type { LangCode } from '../types/guide'
import { apiGetH5Claim } from '../utils/api'

interface ClaimLookupResult {
  code: string
  status: 'PENDING' | 'VERIFIED'
  partName?: string
  remark?: string
}

const props = defineProps<{
  snapshot: SharedTaskSnapshot
  lang?: LangCode
}>()

const gText = (zh: string, en: string) => rawGText(zh, en, props.lang)

const inputId = useId()
const storageKey = computed(() =>
  'ak_claim_view_' + JSON.stringify([props.snapshot.product_id, props.snapshot.entry_code, props.snapshot.audience_key]),
)

const savedCode = ref('')
const expanded = ref(false)
const codeInput = ref('')
const loading = ref(false)
const errorMsg = ref('')
const result = ref<ClaimLookupResult | null>(null)
const normalizedInput = computed(() => codeInput.value.replace(/\s+/g, '').toUpperCase())

let active = true
onBeforeUnmount(() => { active = false })

function onInput(event: Event) {
  const raw = (event.target as HTMLInputElement).value
  codeInput.value = raw.replace(/\s+/g, '').toUpperCase()
  errorMsg.value = ''
}

function openOther() {
  result.value = null
  codeInput.value = ''
  errorMsg.value = ''
  expanded.value = true
}

function closeForm() {
  expanded.value = false
  errorMsg.value = ''
}

async function query(rawCode: string) {
  const code = rawCode.replace(/\s+/g, '').toUpperCase()
  if (!code || loading.value) return
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await apiGetH5Claim(props.snapshot.product_id, code, props.lang)
    if (!active) return
    const next: ClaimLookupResult = {
      code: res.code,
      status: res.status === 'VERIFIED' ? 'VERIFIED' : 'PENDING',
    }
    if ('part_name' in res && typeof res.part_name === 'string' && res.part_name.trim()) {
      next.partName = res.part_name.trim()
    }
    if ('remark' in res && typeof res.remark === 'string' && res.remark.trim()) {
      next.remark = res.remark.trim()
    }
    result.value = next
    expanded.value = false
  } catch (err: any) {
    if (!active) return
    const status = Number(err?.status || 0)
    if (status === 404) {
      errorMsg.value = gText(`未查到口令 ${code}，请核对字母和数字是否输错。`, `Claim code ${code} not found. Please check the letters and digits.`)
    } else {
      errorMsg.value = gText('暂时无法查询，请保留口令直接联系购买店铺。', 'Unable to check status right now. Keep your code and contact the store.')
    }
  } finally {
    if (active) loading.value = false
  }
}

function submit() {
  void query(normalizedInput.value)
}

onMounted(() => {
  try {
    const stored = (sessionStorage.getItem(storageKey.value) || '').trim().toUpperCase()
    if (stored) {
      savedCode.value = stored
      codeInput.value = stored
      void query(stored)
    }
  } catch {
    // 会话存储不可用时仍支持手动输入口令查询
  }
})
</script>

<style scoped>
.claim-lookup {
  min-width: 0;
  border-top: 1px solid #F1F3F5;
}
.menu-row {
  width: 100%;
  min-height: 54px;
  padding: 11px 14px;
  display: flex;
  align-items: center;
  gap: 12px;
  text-align: left;
  background: #fff;
  color: #111827;
}
.menu-row:active {
  background: #F8FAFC;
}
.row-icon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: #F5F6F8;
  color: #374151;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.row-text {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 2px;
}
.row-text strong {
  font-size: 14px;
  font-weight: 600;
  color: #111827;
  line-height: 1.35;
}
.menu-row > :deep(svg) {
  color: #9CA3AF;
  flex-shrink: 0;
}
.lookup-form,
.status-panel {
  display: grid;
  gap: 8px;
  padding: 13px 14px;
  background: #FAFBFD;
}
.form-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.form-head label {
  font-size: 13.5px;
  font-weight: 600;
  color: #111827;
}
.input-row {
  display: flex;
  gap: 8px;
  align-items: stretch;
  min-width: 0;
}
.input-row input {
  flex: 1;
  min-width: 0;
  min-height: 44px;
  padding: 8px 12px;
  font-size: 16px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  letter-spacing: 0.08em;
  color: #111827;
  background: #fff;
  border: 1px solid #EAECF0;
  border-radius: 8px;
}
.input-row input:focus-visible {
  outline: 2px solid #2563EB;
  outline-offset: -1px;
}
.query-btn {
  flex-shrink: 0;
  min-height: 44px;
  padding: 0 18px;
  border-radius: 8px;
  background: #111827;
  color: #fff;
  font-size: 14px;
  font-weight: 600;
}
.query-btn:disabled {
  opacity: 0.5;
  cursor: default;
}
.error-text {
  margin: 0;
  font-size: 13px;
  color: #B45309;
  line-height: 1.5;
}
.hint-text {
  margin: 0;
  font-size: 12px;
  color: #566070;
  line-height: 1.5;
}
.status-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.status-title {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #111827;
  font-size: 14px;
}
.status-title svg {
  color: #2563EB;
}
.code-text {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  letter-spacing: 0.06em;
}
.status-badge {
  font-size: 11px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: 999px;
}
.status-badge.pending {
  background: #EFF6FF;
  color: #2563EB;
}
.status-badge.done {
  background: #F3F4F6;
  color: #111827;
}
.detail-line {
  margin: 0;
  font-size: 13px;
  color: #111827;
  line-height: 1.5;
}
.status-desc {
  margin: 0;
  font-size: 12.5px;
  color: #566070;
  line-height: 1.5;
}
.status-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}
.link-btn {
  display: inline-flex;
  align-items: center;
  min-height: 32px;
  font-size: 13px;
  font-weight: 500;
  color: #2563EB;
  background: transparent;
  padding: 0;
}
.link-btn.muted {
  color: #566070;
}
</style>
