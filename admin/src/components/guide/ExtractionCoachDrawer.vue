<template>
  <div class="ec-backdrop" role="dialog" aria-modal="true" aria-label="AI 建档辅导" @click.self="emit('close')">
    <section class="ec-panel">
      <header class="ec-head">
        <div class="min-w-0">
          <h2>AI 建档辅导{{ productCode ? ` · ${productCode}` : '' }}</h2>
          <p>按获准区间提取、记录真实覆盖、一次只问一件事。采用仅写入私稿，无权自动核准或发布。</p>
        </div>
        <button type="button" class="icon-btn" aria-label="关闭 AI 建档辅导" @click="emit('close')">
          <X :size="18" />
        </button>
      </header>

      <div class="ec-body ak-scroll">
        <div v-if="loadError" role="alert" class="alert-err">
          <span>{{ loadError }}</span>
          <button type="button" class="text-btn" @click="loadInitial">重试</button>
        </div>

        <!-- 1. Start new extraction run -->
        <section class="card">
          <div class="card-head">
            <strong>1. 选择已授权原件开始整理</strong>
            <span class="pill neutral">仅写入私稿</span>
          </div>
          <label v-if="productId && bindings.some(b => !b.product)" class="row-actions">
            <input type="checkbox" v-model="unassigned" :disabled="busy || loading" @change="switchSourceGroup" />
            从未归属原件选择，采用前需核对型号
          </label>
          <p v-if="!availableBindings.length" class="mini-empty">
            本款暂无已授权原件。请先上传并关联本款，或选择未归属原件。
          </p>
          <template v-else>
            <div class="form-row">
              <label class="field">
                <span>原件授权版本</span>
                <select :disabled="busy || loading" v-model="selectedBindingId" @change="resetRun">
                  <option disabled value="">请选择原件及版本</option>
                  <option v-for="b in availableBindings" :key="b.binding_id" :value="b.binding_id">
                    {{ b.label }}
                  </option>
                </select>
              </label>
              <label class="field compact">
                <span>模式</span>
                <select v-model="selectedMode">
                  <option value="offline_rule">本地规则（0 付费）</option>
                  <option value="live_llm">外部模型（需密钥）</option>
                </select>
              </label>
            </div>
            <div class="row-actions">
              <small class="muted">
                {{ selectedMode === 'offline_rule' ? '关闭模型也可完成证据定位与建档。' : '未配置密钥时将明确降级，不伪造结果。' }}
              </small>
              <button type="button" class="btn primary" :disabled="busy || !selectedBindingId" @click="handleCreateRun">
                {{ busy ? '处理中…' : '创建并处理首段' }}
              </button>
            </div>
          </template>
        </section>

        <!-- 2. Recent runs -->
        <section v-if="scopedRuns.length" class="card">
          <div class="card-head">
            <strong>已有整理轮次（{{ scopedRuns.length }}）</strong>
            <button type="button" class="btn" :disabled="loading || busy" @click="loadInitial">
              <RefreshCw :size="13" :class="{ 'animate-spin': loading }" />刷新
            </button>
          </div>
          <div class="run-list">
            <button
              v-for="r in scopedRuns" :disabled="loading || busy"
              :key="r.run_id"
              type="button"
              class="run-item"
              :class="{ active: activeRun?.run_id === r.run_id }"
              @click="selectRun(r.run_id)"
            >
              <span class="min-w-0 truncate">
                <strong>{{ r.source_name }}</strong>
                <small class="muted">{{ r.run_id }} · {{ modeLabel(r.mode) }}</small>
              </span>
              <span class="run-meta">
                <span class="pill mini" :class="r.state">{{ stateLabel(r.state) }}</span>
                <small v-if="r.coverage.known_total && r.coverage.coverage_pct !== null">{{ r.coverage.coverage_pct }}%</small>
                <small v-else>待选页</small>
              </span>
            </button>
          </div>
        </section>

        <!-- 3. Active run workspace -->
        <template v-if="activeRun">
          <div v-if="activeRun.revoked_restricted" role="alert" class="alert-err">
            <span>该原件授权已被撤销，候选正文已收紧隐藏。已发送范围：{{ formatRanges(activeRun.already_sent_ranges) }}</span>
          </div>

          <!-- Coverage bar -->
          <section class="card">
            <div class="card-head">
              <strong>真实读取覆盖</strong>
              <span class="pill" :class="activeRun.state">{{ stateLabel(activeRun.state) }}</span>
            </div>
            <div class="cov-stats">
              <template v-if="activeRun.coverage.known_total">
                <strong>{{ activeRun.coverage.covered_units }} / {{ activeRun.coverage.total }} {{ activeRun.coverage.unit }}</strong>
                <span class="muted">
                  {{ activeRun.coverage.unread_units ? `尚有 ${activeRun.coverage.unread_units} ${activeRun.coverage.unit} 未读` : '已完整覆盖（重叠区不重复计数）' }}
                </span>
              </template>
              <template v-else>
                <strong>总量未知（{{ activeRun.coverage.unit }}）</strong>
                <span class="muted">当前未标记为已读完，请人工选页或粘贴原文。</span>
              </template>
            </div>
            <div v-if="activeRun.coverage.known_total && activeRun.coverage.coverage_pct !== null" class="cov-track">
              <div class="cov-fill" :style="{ width: `${activeRun.coverage.coverage_pct}%` }" />
            </div>
            <div class="row-actions">
              <small class="muted">
                范围：{{ formatRanges(activeRun.coverage.merged_ranges) }} · 请求 {{ activeRun.usage.requests }} 次
                <template v-if="activeRun.simulated"> · 模拟测试数据</template>
                <template v-if="activeRun.usage.cost_status === 'estimated'">
                  · 输入 {{ activeRun.usage.input_tokens }} / 输出 {{ activeRun.usage.output_tokens }} token
                  · 估算 {{ activeRun.usage.cost_fen }} 分，以提供方账单为准
                </template>
                <template v-else-if="activeRun.usage.cost_status === 'unknown'">
                  · 用量回执或报价不完整，费用待核
                </template>
              </small>
              <button
                v-if="hasContinuableChunk && !activeRun.revoked_restricted"
                type="button"
                class="btn primary"
                :disabled="busy"
                @click="handleContinue"
              >
                继续处理剩余区间
              </button>
            </div>
          </section>

          <p v-if="activeRun.coach?.model_code" class="card">
            本轮型号 {{ activeRun.coach.model_code }}。{{ activeRun.coach.product_id ? '仅可采用有明确型号依据的候选。' : '请先创建对应机型，再采用有明确型号依据的候选。' }}
          </p>
          <p v-else-if="activeRun.coach?.model_uncertain" class="card">型号待确认。核实铭牌后再选择对应型号。</p>
          <p class="card">
            {{ modeLabel(activeRun.mode) }}
            <span v-if="activeRun.resolved_model"> · 实际 {{ activeRun.resolved_model }}</span>
            <span v-else-if="activeRun.mode === 'live_llm'"> · {{ activeRun.usage.requests ? '提供方未返回模型版本或本次失败' : '尚无外部调用回执' }}</span>
          </p>
          <!-- Single decisive next question card -->
          <section v-if="activeRun.next_question" class="card coach-card">
            <div class="card-head">
              <strong>当前只需处理 1 件事</strong>
              <span class="pill warn">{{ priorityLabel(activeRun.next_question.priority) }}</span>
            </div>
            <p class="coach-prompt">{{ activeRun.next_question.prompt }}</p>
            <blockquote v-if="activeRun.next_question.excerpt" class="excerpt">
              {{ activeRun.next_question.excerpt }}
              <small v-if="activeRun.next_question.locator" class="loc">{{ formatLocator(activeRun.next_question.locator) }}</small>
            </blockquote>
            <div class="opt-list">
              <button
                v-for="opt in activeRun.next_question.options"
                :key="opt.key"
                type="button"
                class="opt-btn"
                @click="handleCoachOption(opt.key, activeRun.next_question.question_key)"
              >
                <strong>{{ opt.label }}</strong>
                <small>{{ opt.key === 'adopt_selected' ? '只保存已选内容，核准后方可发布' : opt.consequence }}</small>
              </button>
            </div>
            <div class="row-actions">
              <small class="muted">
                {{ activeRun.next_question.remaining_count ? `其余还有 ${activeRun.next_question.remaining_count} 项待核` : '处理完即可进入采用或手工调整' }}
              </small>
              <button type="button" class="text-btn" :disabled="busy" @click="handleCoachOption('defer', activeRun.next_question.question_key)">
                稍后再说
              </button>
            </div>
          </section>

          <!-- Tabs: candidates / conflicts / rejections / chunks -->
          <section v-if="!activeRun.revoked_restricted" class="card">
            <div class="tabs">
              <button type="button" :aria-pressed="tab === 'candidates'" @click="tab = 'candidates'">
                候选事实（{{ activeRun.candidates.length }}）
              </button>
              <button type="button" :aria-pressed="tab === 'conflicts'" @click="tab = 'conflicts'">
                冲突对照（{{ activeRun.conflicts.length }}）
              </button>
              <button type="button" :aria-pressed="tab === 'rejections'" @click="tab = 'rejections'">
                已拦截（{{ activeRun.rejections.length }}）
              </button>
              <button type="button" :aria-pressed="tab === 'chunks'" @click="tab = 'chunks'">
                区间进度（{{ activeRun.chunks.length }}）
              </button>
            </div>

            <div v-if="tab === 'candidates'" class="tab-panel">
              <p v-if="!activeRun.candidates.length" class="mini-empty">本轮暂无可采用候选，可继续剩余区间或回到知识档案手工录入。</p>
              <template v-else>
                <div class="cand-list">
                  <label v-for="c in activeRun.candidates" :key="c.candidate_id" class="cand-row">
                    <input type="checkbox" :value="c.candidate_id" v-model="selectedCandIds" :disabled="!c.adoptable" />
                    <span class="min-w-0">
                      <span class="cand-top">
                        <strong>{{ c.field_code }} · {{ c.item_kind }}</strong>
                        <span v-if="c.quantity_role" class="pill mini neutral">{{ roleLabel(c.quantity_role) }}</span>
                        <span v-if="c.requires_human_decision" class="pill mini warn">须人工核准</span>
                      </span>
                      <span class="cand-val">{{ formatCandidateValue(c) }}</span>
                      <small v-if="!c.adoptable" class="text-[#B45309]">{{ c.pending_reason || '适用型号或图片文字待核实，当前无法采用' }}</small>
                      <small class="excerpt-inline">{{ c.excerpt }} <span v-if="c.locator">({{ formatLocator(c.locator) }})</span></small>
                    </span>
                  </label>
                </div>
                <div class="row-actions">
                  <label v-if="!productId && !activeRun.coach?.model_code" class="field inline-field">
                    <span>归属机型</span>
                    <select v-model="adoptTargetProductId">
                      <option value="">请选择机型</option>
                      <option v-for="p in products" :key="p.id" :value="p.id">{{ p.model_code }}</option>
                    </select>
                  </label>
                  <small v-else class="muted">将写入 {{ activeRun.coach?.model_code || productCode }} 私有草稿，等待厂家核准</small>
                  <small v-if="!resolvedAdoptProductId" class="muted">请先核对本轮型号和目标机型，受限或不匹配时不可采用。</small>
                  <button
                    type="button"
                    class="btn primary"
                    :disabled="busy || loading || !selectedCandIds.length || !resolvedAdoptProductId"
                    @click="handleAdopt"
                  >
                    采用选中（{{ selectedCandIds.length }}）
                  </button>
                </div>
              </template>
            </div>

            <div v-else-if="tab === 'conflicts'" class="tab-panel">
              <p v-if="!activeRun.conflicts.length" class="mini-empty">未检测到同一适用范围内的数值冲突。</p>
              <div v-for="cnf in activeRun.conflicts" :key="cnf.conflict_id" class="cnf-card">
                <strong>{{ cnf.label }}（{{ cnf.field_code }}）</strong>
                <div v-for="v in cnf.values" :key="v.candidate_id" class="cnf-item">
                  <span class="pill mini warn">{{ v.value }}</span>
                  <span class="min-w-0">
                    <span>{{ v.excerpt }}</span>
                    <small v-if="v.locator" class="loc">{{ formatLocator(v.locator) }}</small>
                  </span>
                </div>
              </div>
            </div>

            <div v-else-if="tab === 'rejections'" class="tab-panel">
              <p v-if="!activeRun.rejections.length" class="mini-empty">本轮无被拦截项。</p>
              <div v-for="rej in activeRun.rejections" :key="rej.rejection_id" class="rej-card">
                <div class="cand-top">
                  <span class="pill mini danger">{{ rej.reason_code }}</span>
                  <small v-if="rej.locator" class="loc">{{ formatLocator(rej.locator) }}</small>
                </div>
                <p>{{ rej.message }}</p>
                <small v-if="rej.excerpt" class="muted">{{ rej.excerpt }}</small>
              </div>
            </div>

            <div v-else class="tab-panel">
              <div v-for="ch in activeRun.chunks" :key="ch.chunk_key" class="chk-row">
                <span class="min-w-0">
                  <strong>{{ ch.chunk_key }} · {{ ch.stage }}</strong>
                  <small class="muted">计划 [{{ ch.planned_range.start }}, {{ ch.planned_range.end }}) · 尝试 {{ ch.attempt }} 次</small>
                </span>
                <span class="pill mini" :class="ch.state">{{ stateLabel(ch.state) }}</span>
              </div>
            </div>
          </section>
        </template>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useMessage } from 'naive-ui'
import { RefreshCw, X } from 'lucide-vue-next'
import type {
  ExtractionCandidateDTO,
  ExtractionRunDetailDTO,
  ExtractionRunSummaryDTO,
  SourceVersionDTO,
  WorkspaceProduct,
} from '../../types'
import {
  apiAdoptExtraction,
  apiAnswerExtraction,
  apiContinueExtraction,
  apiCreateExtraction,
  apiGetExtraction,
  apiListExtractions,
  apiListSources,
} from '../../utils/api'

const props = defineProps<{
  products: WorkspaceProduct[]
  productId: string | null
  productCode?: string
}>()
const emit = defineEmits<{ close: [] }>()

const message = useMessage()
const loading = ref(false)
const busy = ref(false)
const loadError = ref('')
const sources = ref<SourceVersionDTO[]>([])
const runs = ref<ExtractionRunSummaryDTO[]>([])
const activeRun = ref<ExtractionRunDetailDTO | null>(null)
const selectedBindingId = ref('')
const selectedMode = ref<'offline_rule' | 'live_llm'>('offline_rule')
const tab = ref<'candidates' | 'conflicts' | 'rejections' | 'chunks'>('candidates')
const selectedCandIds = ref<string[]>([])
const adoptTargetProductId = ref('')

function resetRun() {
  activeRun.value = null
  selectedCandIds.value = []
  adoptTargetProductId.value = ''
  tab.value = 'candidates'
}
const scopedRuns = computed(() => runs.value.filter(r =>
  (!props.productId || !r.product_id || props.productId === r.product_id) && r.binding_id === selectedBindingId.value))
const resolvedAdoptProductId = computed(() => {
  const run = activeRun.value
  if (!run || run.binding_id !== selectedBindingId.value || run.revoked_restricted || run.coach?.model_uncertain) return ''
  const target = props.productId || adoptTargetProductId.value || run.product_id || run.coach?.product_id
  const product = props.products.find(p => p.id === target)
  if (!product || (run.product_id && run.product_id !== target)
    || (run.coach?.product_id && run.coach.product_id !== target)
    || (run.coach?.model_code && product.model_code.toLowerCase() !== run.coach.model_code.toLowerCase())) return ''
  return product.id
})

const unassigned = ref(false)
function switchSourceGroup() {
  resetRun()
  selectedBindingId.value = ''
  loadError.value = ''
}
const bindings = computed(() => {
  const out: Array<{ binding_id: string; label: string; product: boolean }> = []
  const seen = new Set<string>()
  for (const s of sources.value) {
    if (s.ingest_state !== 'ready') continue
    for (const b of s.bindings || []) {
      if (b.decision === 'revoke' || seen.has(b.binding_id)) continue
      if (props.productId && b.product_id && b.product_id !== props.productId) continue
      seen.add(b.binding_id)
      const tag = b.product_id ? `已归属` : '未归属'
      const ai = b.ai_allowed ? ' · AI已许' : ' · 仅本地'
      out.push({ binding_id: b.binding_id, product: !!b.product_id, label: `${s.original_name} v${s.version_no} (${tag}${ai})` })
    }
  }
  return out
})

const availableBindings = computed(() =>
  bindings.value.filter(b => !props.productId || (unassigned.value ? !b.product : b.product)))
const hasContinuableChunk = computed(() =>
  Boolean(activeRun.value?.chunks.some(c => c.state === 'pending' || c.state === 'failed')),
)

function stateLabel(st: string): string {
  const map: Record<string, string> = {
    pending: '待处理',
    leased: '处理中',
    running: '处理中',
    succeeded: '已完成',
    partial: '部分完成',
    failed: '失败',
    cancelled: '已取消',
    revoked: '已撤权',
  }
  return map[st] || st
}

function modeLabel(m: string): string {
  if (m === 'offline_rule') return '本地规则'
  if (m === 'mock_llm') return '模拟测试'
  return '外部模型'
}

function priorityLabel(p: string): string {
  const map: Record<string, string> = {
    safety: '安全/越权',
    identity_and_model: '型号核对',
    scope_and_package: '包装差异',
    coverage_gap: '未读区间',
    service_exit: '服务边界',
    ready: '待采用',
  }
  return map[p] || p
}

function roleLabel(r: string): string {
  const map: Record<string, string> = {
    pack_qty: '随箱量',
    step_usage: '本步用量',
    length: '长度',
    duration: '时长',
  }
  return map[r] || r
}

function formatRanges(ranges: Array<{ start: number; end: number }>): string {
  if (!ranges || !ranges.length) return '无'
  return ranges.map(r => `[${r.start}, ${r.end})`).join(', ')
}

function formatLocator(loc: Record<string, any>): string {
  if (loc.type === 'text' && typeof loc.start === 'number') return `字符 ${loc.start}-${loc.end}`
  if (loc.type === 'pdf' && loc.page) return `第 ${loc.page} 页`
  if (loc.type === 'table') return `${loc.header || ''} / ${loc.cell || ''}`
  return loc.type || ''
}

function formatCandidateValue(c: ExtractionCandidateDTO): string {
  const v = c.proposed_value || {}
  if (v.model_code) return `型号：${v.model_code}`
  if (v.part_name !== undefined && v.quantity !== undefined) return `${v.scope || ''} ${v.part_name}：${v.quantity}${v.unit || ''}`
  if (v.usage_qty !== undefined) return `本步使用：${v.usage_qty}${v.unit || ''}`
  if (v.value !== undefined && v.unit) return `${v.value} ${v.unit}`
  if (v.duration !== undefined) return `长按 ${v.duration}${v.unit || ''}`
  if (v.phrase) return `问法别名：${v.phrase}`
  if (v.notice) return v.notice
  return JSON.stringify(v)
}

async function loadInitial() {
  loading.value = true
  loadError.value = ''
  try {
    const [srcRes, runRes] = await Promise.all([
      apiListSources(),
      apiListExtractions(),
    ])
    sources.value = srcRes.items || []
    runs.value = runRes.items || []
    if (!bindings.value.some(b => !b.product)) unassigned.value = false
    if (!availableBindings.value.some(b => b.binding_id === selectedBindingId.value)) {
      const previous = selectedBindingId.value
      resetRun()
      const [only] = availableBindings.value
      selectedBindingId.value = !previous && availableBindings.value.length === 1 && only?.product ? only.binding_id : ''
      if (previous) {
        loadError.value = '原件授权已变化，请先重新核对所选资料。'
        return
      }
    }
    if (activeRun.value) {
      await selectRun(activeRun.value.run_id)
    } else if (scopedRuns.value.length) {
      await selectRun(scopedRuns.value[0].run_id)
    }
  } catch (err: any) {
    resetRun()
    sources.value = []
    runs.value = []
    selectedBindingId.value = ''
    loadError.value = err?.message || '读取整理任务失败'
  } finally {
    loading.value = false
  }
}

async function selectRun(runId: string) {
  resetRun()
  if (!scopedRuns.value.some(r => r.run_id === runId)) return
  loading.value = true
  loadError.value = ''
  try {
    const detail = await apiGetExtraction(runId)
    activeRun.value = detail
    selectedCandIds.value = []
  } catch (err: any) {
    loadError.value = err?.message || '读取轮次详情失败'
  } finally {
    loading.value = false
  }
}

async function handleCreateRun() {
  if (!selectedBindingId.value || busy.value || loading.value) return
  resetRun()
  busy.value = true
  loadError.value = ''
  try {
    const detail = await apiCreateExtraction({
      binding_id: selectedBindingId.value,
      mode: selectedMode.value,
      process_first_chunk: true,
    })
    activeRun.value = detail
    selectedCandIds.value = []
    message.success(detail.state === 'succeeded' ? '已完成整理，请核对候选' : '已创建轮次，请检查未读区间和暂停原因')
    const runRes = await apiListExtractions()
    runs.value = runRes.items || []
  } catch (err: any) {
    loadError.value = err?.message || '创建整理轮次失败'
  } finally {
    busy.value = false
  }
}

async function handleContinue() {
  if (!activeRun.value) return
  busy.value = true
  loadError.value = ''
  try {
    const detail = await apiContinueExtraction(activeRun.value.run_id, { max_chunks: 1 })
    activeRun.value = detail
    selectedCandIds.value = []
    message.success('已续跑下一区间')
    const runRes = await apiListExtractions()
    runs.value = runRes.items || []
  } catch (err: any) {
    loadError.value = err?.message || '继续处理失败'
  } finally {
    busy.value = false
  }
}

async function handleCoachOption(optKey: string, qKey: string) {
  if (optKey === 'continue_run') {
    await handleContinue()
    return
  }
  if (optKey === 'adopt_selected') {
    tab.value = 'candidates'
    return
  }
  if (!activeRun.value || busy.value) return
  busy.value = true
  try {
    activeRun.value = await apiAnswerExtraction(activeRun.value.run_id, qKey, optKey)
    tab.value = 'candidates'
    selectedCandIds.value = []
    message.success(optKey.startsWith('pick:') ? '已保存型号和候选范围' : '已保存待核记录')
  } catch (err: any) {
    message.error(err?.message || '保存回答失败')
  } finally {
    busy.value = false
  }
}

async function handleAdopt() {
  if (busy.value || loading.value || !activeRun.value || !selectedCandIds.value.length || !resolvedAdoptProductId.value) return
  busy.value = true
  loadError.value = ''
  try {
    const key = `adopt_${activeRun.value.run_id}_${Date.now()}`
    const res = await apiAdoptExtraction(activeRun.value.run_id, {
      product_id: resolvedAdoptProductId.value,
      request_key: key,
      candidate_ids: selectedCandIds.value,
    })
    selectedCandIds.value = []
    message.success(`已采用 ${res.adopted_count} 条候选到私有草稿（待人工核准）`)
  } catch (err: any) {
    loadError.value = err?.message || '采用候选失败'
  } finally {
    busy.value = false
  }
}

onMounted(loadInitial)
</script>

<style scoped>
.ec-backdrop {
  position: fixed; inset: 0; z-index: 60;
  background: rgba(15, 23, 42, 0.42);
  display: flex; justify-content: flex-end;
}
.ec-panel {
  width: min(720px, 100vw); height: 100%;
  background: #F5F6F8;
  display: flex; flex-direction: column;
  box-shadow: -8px 0 32px rgba(15, 23, 42, 0.14);
}
.ec-head {
  background: #FFFFFF; border-bottom: 1px solid #EAECF0;
  padding: 16px 20px; display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
}
.ec-head h2 { margin: 0; font-size: 16px; font-weight: 700; color: #111827; }
.ec-head p { margin: 4px 0 0; font-size: 12px; color: #667085; line-height: 1.5; }
.icon-btn {
  width: 34px; height: 34px; border: 1px solid #EAECF0; border-radius: 8px;
  background: #FFF; color: #475467; display: grid; place-items: center; cursor: pointer; flex-shrink: 0;
}
.ec-body { padding: 16px 20px 28px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 12px; }
.card {
  background: #FFFFFF; border: 1px solid #EAECF0; border-radius: 12px; padding: 14px 16px;
  display: flex; flex-direction: column; gap: 10px;
}
.coach-card { border-color: #BFDBFE; background: #F8FAFC; }
.card-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.card-head strong { font-size: 13px; color: #111827; }
.form-row { display: grid; grid-template-columns: 1fr 160px; gap: 10px; }
@media (max-width: 640px) { .form-row { grid-template-columns: 1fr; } }
.field { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.field.inline-field { flex-direction: row; align-items: center; gap: 6px; }
.field span { font-size: 12px; color: #475467; font-weight: 500; white-space: nowrap; }
.field select {
  width: 100%; height: 34px; border: 1px solid #D0D5DD; border-radius: 8px; padding: 0 10px;
  font-size: 13px; color: #111827; background: #FFF;
}
.row-actions { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  height: 32px; padding: 0 12px; border: 1px solid #D0D5DD; border-radius: 8px;
  background: #FFF; color: #111827; font-size: 12px; font-weight: 600; cursor: pointer;
}
.btn.primary { background: #111827; border-color: #111827; color: #FFF; }
.btn:disabled { opacity: 0.45; cursor: not-allowed; }
.text-btn { background: none; border: none; color: #2563EB; font-size: 12px; font-weight: 600; cursor: pointer; padding: 0; }
.muted { font-size: 12px; color: #667085; }
.mini-empty { font-size: 12px; color: #667085; margin: 0; }
.alert-err {
  background: #FEF3F2; border: 1px solid #FECDCA; color: #B42318; border-radius: 10px;
  padding: 10px 12px; font-size: 12px; display: flex; justify-content: space-between; align-items: center; gap: 10px;
}
.pill {
  display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px;
  font-size: 11px; font-weight: 600; background: #F2F4F7; color: #475467; white-space: nowrap;
}
.pill.mini { font-size: 10px; padding: 1px 7px; }
.pill.succeeded { background: #ECFDF3; color: #027A48; }
.pill.partial, .pill.warn, .pill.pending { background: #FFFAEB; color: #B54708; }
.pill.failed, .pill.revoked, .pill.danger { background: #FEF3F2; color: #B42318; }
.pill.neutral { background: #EFF4FF; color: #2563EB; }
.run-list { display: flex; flex-direction: column; gap: 6px; }
.run-item {
  width: 100%; text-align: left; border: 1px solid #EAECF0; border-radius: 8px; padding: 9px 11px;
  background: #FFF; display: flex; justify-content: space-between; align-items: center; gap: 10px; cursor: pointer;
}
.run-item.active { border-color: #2563EB; background: #EFF6FF; }
.run-item strong { display: block; font-size: 13px; color: #111827; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.run-meta { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.cov-stats { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; flex-wrap: wrap; }
.cov-stats strong { font-size: 15px; color: #111827; }
.cov-track { width: 100%; height: 6px; background: #EAECF0; border-radius: 999px; overflow: hidden; }
.cov-fill { height: 100%; background: #2563EB; transition: width 0.25s ease; }
.coach-prompt { margin: 0; font-size: 14px; font-weight: 600; color: #111827; line-height: 1.5; }
.excerpt {
  margin: 0; padding: 8px 10px; background: #FFF; border-left: 3px solid #2563EB; border-radius: 4px;
  font-size: 12px; color: #344054; word-break: break-word;
}
.loc { display: block; margin-top: 3px; font-size: 11px; color: #667085; }
.opt-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 8px; }
.opt-btn {
  text-align: left; background: #FFF; border: 1px solid #D0D5DD; border-radius: 8px; padding: 9px 10px;
  cursor: pointer; display: flex; flex-direction: column; gap: 2px;
}
.opt-btn:hover { border-color: #2563EB; }
.opt-btn strong { font-size: 12px; color: #111827; }
.opt-btn small { font-size: 11px; color: #667085; line-height: 1.4; }
.tabs { display: flex; gap: 6px; flex-wrap: wrap; border-bottom: 1px solid #EAECF0; padding-bottom: 8px; }
.tabs button {
  height: 28px; padding: 0 10px; border-radius: 6px; border: 1px solid transparent;
  background: transparent; color: #475467; font-size: 12px; font-weight: 600; cursor: pointer;
}
.tabs button[aria-pressed='true'] { background: #111827; color: #FFF; }
.tab-panel { display: flex; flex-direction: column; gap: 8px; }
.cand-list { display: flex; flex-direction: column; gap: 8px; max-height: 320px; overflow-y: auto; }
.cand-row {
  display: flex; align-items: flex-start; gap: 8px; padding: 8px 10px;
  border: 1px solid #EAECF0; border-radius: 8px; background: #FAFBFD; cursor: pointer;
}
.cand-row input { margin-top: 3px; }
.cand-top { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.cand-top strong { font-size: 12px; color: #111827; }
.cand-val { display: block; font-size: 13px; font-weight: 600; color: #111827; margin: 2px 0; }
.excerpt-inline { display: block; font-size: 11px; color: #667085; word-break: break-word; }
.cnf-card, .rej-card {
  border: 1px solid #EAECF0; border-radius: 8px; padding: 10px; display: flex; flex-direction: column; gap: 6px;
}
.cnf-item { display: flex; align-items: flex-start; gap: 8px; font-size: 12px; color: #344054; }
.rej-card p { margin: 0; font-size: 12px; color: #344054; }
.chk-row {
  display: flex; justify-content: space-between; align-items: center; gap: 8px;
  padding: 8px 10px; border: 1px solid #EAECF0; border-radius: 8px;
}
.chk-row strong { display: block; font-size: 12px; color: #111827; }
</style>
