<template>
  <article class="sheet public-section" :aria-label="loc.bi('买家看到的内容', 'Buyer Preview')" :aria-busy="busy">
    <div class="band row between">
      <b>{{ loc.bi('买家看到的内容', 'Buyer Preview') }}</b>
      <a v-if="previewUrl && published" class="plain" :href="previewUrl" target="_blank" rel="noopener">{{ loc.bi('查看买家指南', 'Open Live Guide') }}</a>
    </div>
    <div class="pad col">
      <p v-if="!published">{{ stopped ? loc.bi('当前已停发或需核实版本。', 'Currently paused or pending review.') : loc.bi('尚未发布。核准和试用不会改变买家页面。', 'Not published yet. Approvals and trials stay private.') }}</p>
      <p v-else-if="product.read_mode !== 'v1'">{{ loc.bi('已发布旧版。请从买家指南按硬件批次查看。', 'Legacy edition live. View by hardware batch.') }}</p>
      <template v-else>
        <p v-if="message" role="status">{{ message }}</p>
        <p v-else-if="busy" role="status">{{ loc.bi('正在核对原入口与正式版本…', 'Verifying entry and live edition…') }}</p>
        <template v-else-if="snapshot">
          <small>{{ loc.bi(`线上第 ${snapshot.release_no} 版`, `Live v${snapshot.release_no}`) }} · {{ snapshot.locked_channel === 'AMAZON_PURE_SUPPORT' ? loc.bi('亚马逊站内', 'Amazon') : loc.bi('直销', 'Direct') }} · {{ snapshot.lang === 'en' ? 'EN' : loc.bi('中文', 'ZH') }} · {{ loc.bi('整机通用', 'All units') }}</small>

          <!-- Path A: Guide Directory Targets (gi1 protocol) -->
          <template v-if="targets.length">
            <div v-if="targets.length > 1" class="row">
              <button
                v-for="t in targets"
                :key="t.item_id"
                class="cmd"
                :aria-pressed="current?.item_id === t.item_id"
                @click="load(t.item_id)"
              >
                {{ t.title }}
              </button>
            </div>
            <template v-if="current">
              <div class="row between">
                <b>{{ current.title }}</b>
                <small>{{ loc.bi(`第 ${current.rev} 稿`, `r${current.rev}`) }} · {{ current.source }}</small>
              </div>
              <div class="row">
                <button v-if="index > 0" class="plain" @click="load(current.item_id, index - 1)">{{ loc.bi('上一屏', 'Prev') }}</button>
                <small>{{ loc.bi('买家画面 · 只读', 'Buyer view · Read-only') }} · {{ index + 1 }} / {{ screens.length }}</small>
                <button v-if="index + 1 < screens.length" class="plain" @click="load(current.item_id, index + 1)">{{ loc.bi('下一屏', 'Next') }}</button>
              </div>
              <div v-if="screen" class="buyer-preview" inert>
                <GuideTargetView
                  :key="current.item_id + ':' + index"
                  mode="consumer"
                  :snapshot="snapshot"
                  :target="current"
                  :step-index="screen.step"
                  :phase="screen.phase"
                  :clarified="!screen.question"
                />
              </div>
            </template>
          </template>

          <!-- Path B: Published Knowledge Archive Tasks (snapshot.tasks / linked faults) -->
          <template v-else-if="legacySectionTasks.length || legacyLinkedFaults.length">
            <div v-if="legacySectionTasks.length" class="task-preview-list">
              <article v-for="task in legacySectionTasks" :key="task.item_id" class="task-preview-card">
                <div class="row between">
                  <b>{{ task.payload?.title || task.item_id }}</b>
                  <span class="pub-pill">{{ loc.bi('已发布', 'Live') }} · r{{ task.rev }}</span>
                </div>
                <p v-if="task.payload?.goal" class="task-goal">{{ task.payload.goal }}</p>
                <ol v-if="taskSteps(task).length" class="task-step-list">
                  <li v-for="(st, sIdx) in taskSteps(task)" :key="st.item_id">
                    <span class="step-idx">{{ sIdx + 1 }}</span>
                    <div class="step-body">
                      <strong>{{ st.payload?.title || loc.bi('操作步骤', 'Step') }}</strong>
                      <p v-if="st.payload?.instruction">{{ st.payload.instruction }}</p>
                      <small v-if="st.payload?.success_check || st.payload?.expected_result">
                        {{ loc.bi('核对结果：', 'Check: ') }}{{ st.payload.success_check || st.payload.expected_result }}
                      </small>
                    </div>
                  </li>
                </ol>
                <p v-else class="task-empty-steps">{{ loc.bi('此任务暂未挂载操作步骤，买家可直接查看说明或转交人工。', 'No steps attached yet. Buyers can view summary or contact support.') }}</p>
                <div v-if="taskExit(task)" class="task-exit-note">
                  <strong>{{ loc.bi('异常交接：', 'Escalation: ') }}</strong>{{ taskExit(task)?.payload?.title || taskExit(task)?.payload?.symptom_title || loc.bi('联系人工客服', 'Contact Support') }}
                  <span v-if="taskExit(task)?.payload?.text || taskExit(task)?.payload?.message">
                    — {{ taskExit(task)?.payload?.text || taskExit(task)?.payload?.message }}
                  </span>
                </div>
              </article>
            </div>

            <div v-if="legacyLinkedFaults.length" class="task-preview-list">
              <article v-for="fault in legacyLinkedFaults" :key="fault.item_id" class="task-preview-card fault-card">
                <div class="row between">
                  <b>{{ fault.payload?.title || fault.payload?.symptom_title || fault.item_id }}</b>
                  <span class="pub-pill">{{ loc.bi('已发布故障出口', 'Live fault exit') }} · r{{ fault.rev }}</span>
                </div>
                <p v-if="fault.payload?.text || fault.payload?.symptom_desc" class="task-goal">
                  {{ fault.payload?.text || fault.payload?.symptom_desc }}
                </p>
              </article>
            </div>
          </template>

          <p v-else>{{ loc.bi('本栏暂无已公开的通用图文。其他适用范围请从买家指南核实。', 'No published items in this section yet.') }}</p>
        </template>
        <div class="row">
          <button type="button" class="plain" :disabled="busy" @click="reload">{{ loc.bi('重新核实', 'Re-verify') }}</button>
          <button v-if="changed" class="cmd" @click="emit('refresh')">{{ loc.bi('刷新产品状态', 'Refresh Status') }}</button>
        </div>
      </template>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import GuideTargetView from '@shared/task-runner/GuideTargetView.vue'
import { useLocaleStore } from '../../stores/useLocaleStore'
import type {
  GuideCategory,
  GuidePhase,
  SharedKnowledgeItem,
  SharedTaskSnapshot,
} from '@shared/task-runner/taskRunnerModel'
import type { WorkspaceProduct } from '../../types'

const loc = useLocaleStore()

const props = defineProps<{ product: WorkspaceProduct; category: GuideCategory; previewUrl?: string }>()
const emit = defineEmits<{ refresh: []; loaded: [snap: SharedTaskSnapshot | undefined] }>()

const snapshot = ref<SharedTaskSnapshot>()
const busy = ref(false)
const message = ref('')
const changed = ref(false)
const selected = ref('')
const index = ref(0)

const published = computed(() => ['v1_published', 'legacy_published'].includes(props.product.official_status || ''))
const stopped = computed(() => ['v1_suspended', 'v1_corrupted'].includes(props.product.official_status || ''))
const targets = computed(() => snapshot.value?.directory?.targets.filter((t) => t.category === props.category) || [])
const current = computed(() => targets.value.find((t) => t.item_id === selected.value))

function normalizeSceneToCategory(scene: unknown): GuideCategory {
  const s = String(scene || '').toLowerCase()
  if (s === 'install' || s === 'unboxing_install') return 'install'
  if (s === 'fault' || s === 'fault_diagnosis') return 'fault'
  if (s === 'manual') return 'manual'
  return 'use'
}

const legacySectionTasks = computed<SharedKnowledgeItem[]>(() => {
  const list = snapshot.value?.tasks || []
  return list.filter((t) => normalizeSceneToCategory(t.payload?.scene) === props.category)
})

const legacyLinkedFaults = computed<SharedKnowledgeItem[]>(() => {
  if (props.category !== 'fault' || !snapshot.value) return []
  const out: SharedKnowledgeItem[] = []
  const seen = new Set<string>()
  const items = snapshot.value.items || {}
  for (const task of snapshot.value.tasks || []) {
    for (const rf of task.refs || []) {
      if (rf.slot === 'failure_exit') {
        const target = items[rf.target_id]
        if (target && target.item_kind === 'fault' && !seen.has(target.item_id)) {
          seen.add(target.item_id)
          out.push(target)
        }
      }
    }
  }
  return out
})

function taskSteps(task: SharedKnowledgeItem): SharedKnowledgeItem[] {
  const items = snapshot.value?.items || {}
  return [...(task.refs || [])]
    .filter((r) => r.slot === 'steps')
    .sort((a, b) => Number(a.position || 0) - Number(b.position || 0))
    .map((r) => items[r.target_id])
    .filter((it): it is SharedKnowledgeItem => Boolean(it))
}

function taskExit(task: SharedKnowledgeItem): SharedKnowledgeItem | null {
  const items = snapshot.value?.items || {}
  const refEdge = (task.refs || []).find((r) => r.slot === 'failure_exit')
  return refEdge ? items[refEdge.target_id] || null : null
}

type Screen = { phase: GuidePhase; step: number; question?: boolean }
const screens = computed(() => {
  const t = current.value
  const result: Screen[] = []
  if (!t?.steps.length) return result
  if (t.kind === 'diagnose') result.push({ step: 0, phase: 'step', question: true })
  if (t.prerequisite && ['action', 'diagnose'].includes(t.kind)) result.push({ step: 0, phase: 'precheck' })
  t.steps.forEach((_, i) => {
    if (!i || t.kind !== 'checklist') result.push({ step: i, phase: 'step' })
  })
  if (['action', 'diagnose'].includes(t.kind)) result.push({ step: t.steps.length - 1, phase: 'result' })
  return result
})
const screen = computed(() => screens.value[index.value])

let active: AbortController | undefined
function clear() {
  active?.abort()
  active = undefined
  snapshot.value = undefined
  busy.value = false
  message.value = ''
  changed.value = false
}

async function load(id = '', page = 0) {
  clear()
  selected.value = id
  index.value = page
  if (props.product.official_status !== 'v1_published' || document.hidden) {
    emit('loaded', undefined)
    return
  }
  const p = props.product
  const channel = p.channels[0]
  const entry = channel?.short_code
  if (!entry || !p.state_event_id) {
    message.value = '没有可核实的正式入口。请先核对发布记录。'
    emit('loaded', undefined)
    return
  }
  const c = (active = new AbortController())
  const timeout = window.setTimeout(() => c.abort(), 12000)
  busy.value = true
  try {
    const query = new URLSearchParams({ entry, lang: 'zh', variant: 'default', pack: 'default', spec: 'default' })
    const response = await fetch('/api/h5/models/' + encodeURIComponent(p.id) + '/published?' + query, {
      signal: c.signal,
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
    })
    if (active !== c) return
    if (!response.ok) {
      if ([403, 404, 409, 410, 423].includes(response.status)) {
        changed.value = true
        message.value = '入口、发布或授权状态已变化，已收起原画面。'
        emit('loaded', undefined)
        return
      }
      throw new Error()
    }
    const view = (await response.json()) as SharedTaskSnapshot
    if (active !== c) return
    if (
      view.product_id !== p.id ||
      view.event_id !== p.state_event_id ||
      view.entry_code !== entry ||
      view.locked_channel !== channel.channel_compliance_profile ||
      view.release_no !== p.release_no
    ) {
      changed.value = true
      message.value = '当前入口或版本与工作台不同，请先刷新产品状态。'
      emit('loaded', undefined)
      return
    }
    if (
      !view.scope_matched ||
      view.needs_scope_selection ||
      view.lang !== 'zh' ||
      [view.variant, view.pack, view.spec].some((v) => v !== 'default')
    ) {
      message.value = '此入口需先核对款式、包装、规格或语言，请从买家指南选择。'
      emit('loaded', view)
      return
    }
    const list = view.directory?.targets.filter((t) => t.category === props.category) || []
    if (id && list.length && !list.some((t) => t.item_id === id)) {
      message.value = '本项已无法核实，请重新读取本栏。'
      selected.value = ''
      emit('loaded', view)
      return
    }
    selected.value = id || list[0]?.item_id || ''
    snapshot.value = view
    emit('loaded', view)
    if (index.value >= screens.value.length) index.value = 0
  } catch {
    if (active === c) {
      message.value = '暂时无法核实正式内容，请检查网络后重试。'
      emit('loaded', undefined)
    }
  } finally {
    window.clearTimeout(timeout)
    if (active === c) {
      busy.value = false
      active = undefined
    }
  }
}

function reload() {
  if (!busy.value) void load(selected.value, index.value)
}
function offline() {
  clear()
  message.value = '网络已断开，已收起正式内容。请联网后重新核实。'
}
function visibility() {
  if (document.hidden) clear()
  else reload()
}

watch(
  () => [
    props.product.id,
    props.product.state_event_id,
    props.product.official_status,
    props.category,
    props.product.channels[0]?.short_code,
    props.product.channels[0]?.channel_compliance_profile,
  ],
  () => void load(),
  { immediate: true },
)
onMounted(() => {
  window.addEventListener('focus', reload)
  window.addEventListener('offline', offline)
  document.addEventListener('visibilitychange', visibility)
})
onBeforeUnmount(() => {
  clear()
  window.removeEventListener('focus', reload)
  window.removeEventListener('offline', offline)
  document.removeEventListener('visibilitychange', visibility)
})
</script>

<style scoped>
.public-section {
  overflow-wrap: anywhere;
  background: #ffffff;
  border: 1px solid #eaecf0;
  border-radius: 12px;
  overflow: clip;
}
.band {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 13px 18px;
  border-bottom: 1px solid #eaecf0;
  font-size: 14px;
}
.pad {
  padding: 16px 18px;
}
.col {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.between {
  justify-content: space-between;
}
.plain {
  color: #2563eb;
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
  cursor: pointer;
}
.plain:hover {
  text-decoration: underline;
}
.cmd {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 32px;
  padding: 0 12px;
  border: 1px solid #d0d5dd;
  border-radius: 8px;
  background: #ffffff;
  font-size: 12.5px;
  color: #111827;
  cursor: pointer;
}
.public-section .cmd[aria-pressed='true'] {
  color: #ffffff;
  background: #111827;
  border-color: #111827;
}
.buyer-preview {
  width: 100%;
  max-width: 400px;
  box-sizing: border-box;
  margin: 0 auto;
  padding: 14px;
  border: 1px solid #eaecf0;
  border-radius: 12px;
  overflow: hidden;
}
.task-preview-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.task-preview-card {
  border: 1px solid #eaecf0;
  border-radius: 10px;
  background: #f9fafb;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.task-preview-card.fault-card {
  background: #fffcf5;
  border-color: #fef0c7;
}
.pub-pill {
  font-size: 11px;
  font-weight: 550;
  padding: 2px 8px;
  border-radius: 999px;
  background: #ecfdf3;
  color: #027a48;
  border: 1px solid #d1fadf;
  white-space: nowrap;
}
.task-goal {
  margin: 0;
  font-size: 13px;
  color: #475467;
  line-height: 1.55;
}
.task-step-list {
  margin: 2px 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.task-step-list li {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  background: #ffffff;
  border: 1px solid #eaecf0;
}
.step-idx {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #111827;
  color: #ffffff;
  font-size: 11.5px;
  font-weight: 600;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.step-body {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.step-body strong {
  font-size: 13.5px;
  color: #111827;
}
.step-body p {
  margin: 0;
  font-size: 12.5px;
  color: #344054;
  line-height: 1.55;
}
.step-body small {
  font-size: 12px;
  color: #2563eb;
}
.task-empty-steps {
  margin: 0;
  font-size: 12.5px;
  color: #667085;
}
.task-exit-note {
  font-size: 12px;
  color: #b54708;
  background: #fffaeb;
  border: 1px solid #fef0c7;
  border-radius: 8px;
  padding: 8px 10px;
  line-height: 1.5;
}
small {
  color: #667085;
  font-size: 12px;
}
</style>
