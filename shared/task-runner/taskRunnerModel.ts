// Shared deterministic task runner types & helpers for BOTH Consumer H5 and Merchant Private Trial.

export interface SharedRefItem {
  slot: string
  target_id: string
  position: number
}

export interface SharedKnowledgeItem {
  item_id: string
  item_kind: string
  rev: number
  payload: Record<string, any>
  refs: SharedRefItem[]
}

export interface SharedScopeOption {
  dimension?: 'variant' | 'pack' | 'spec' | string
  value?: string
  variant_key: string
  label: string
  visual_cue: string
  photo_url: string
}

export interface SharedTaskSnapshot {
  read_mode: 'v1'
  product_id: string
  model_code: string
  event_id?: string | null
  release_no?: number | null
  occurred_at?: string | null
  locked_channel: string
  entry_code?: string | null
  audience_key: string | null
  lang: string | null
  variant: string | null
  pack?: string | null
  spec?: string | null
  supported_langs: string[]
  needs_scope_selection?: boolean
  needs_variant_selection: boolean
  scope_dimension?: 'variant' | 'pack' | 'spec' | string | null
  scope_prompt?: string
  scope_options?: SharedScopeOption[]
  variant_options: SharedScopeOption[]
  scope_matched?: boolean
  variant_matched: boolean
  tasks: SharedKnowledgeItem[]
  items: Record<string, SharedKnowledgeItem>
  support_contact: Record<string, any>
  expired_policy_ids?: string[]
}

export type SharedTaskPhase = 'scope' | 'home' | 'precheck' | 'step' | 'result' | 'done' | 'handoff'
export type SharedResultSubmitState =
  | 'idle'
  | 'submitting'
  | 'recorded'
  | 'ended_local'
  | 'submit_failed'
  | 'blocked'

export interface SharedBookmarkNotice {
  task_id: string
  title: string
  stepIdx: number
  stale: boolean
}

export function getScopeOptions(snapshot: SharedTaskSnapshot | null): SharedScopeOption[] {
  if (!snapshot) return []
  const list = Array.isArray(snapshot.scope_options) && snapshot.scope_options.length
    ? snapshot.scope_options
    : snapshot.variant_options || []
  return list
}

export function needsScopeSelection(snapshot: SharedTaskSnapshot | null): boolean {
  if (!snapshot) return false
  return Boolean(snapshot.needs_scope_selection ?? snapshot.needs_variant_selection)
}

export function getScopeDimensionLabel(dim?: string | null): string {
  if (dim === 'pack') return '包装'
  if (dim === 'spec') return '规格'
  return '款式'
}

export function getScopePrompt(snapshot: SharedTaskSnapshot | null): string {
  if (snapshot?.scope_prompt) return snapshot.scope_prompt
  const dim = snapshot?.scope_dimension || 'variant'
  if (dim === 'pack') return '请选择你收到的出厂包装'
  if (dim === 'spec') return '请选择你的安装规格'
  return '请选择你手里的硬件款式'
}

export function getTaskSteps(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'steps')
    .sort((a, b) => Number(a.position || 0) - Number(b.position || 0))
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getTaskSafety(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'safety' || r.slot === 'safety_warnings')
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getTaskPackItems(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'pack_lines' || r.slot === 'parts')
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getTaskExits(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'failure_exit')
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getStepMedia(
  snapshot: SharedTaskSnapshot | null,
  step: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !step) return []
  const mids = Array.isArray(step.payload?.media_ids) ? step.payload.media_ids : []
  return mids
    .map((id: string) => snapshot.items[id])
    .filter((it): it is SharedKnowledgeItem => Boolean(it && it.item_kind === 'media' && it.payload?.public_url))
}

export function resolveEventTypeFromScene(sceneRaw: unknown): 'INSTALL_DONE' | 'FAULT_SOLVED' | null {
  const sc = String(sceneRaw || '').trim().toLowerCase()
  if (['install', 'unboxing_install', 'setup', 'installation'].includes(sc)) return 'INSTALL_DONE'
  if (['fault', 'fault_diagnosis', 'troubleshooting', 'repair'].includes(sc)) return 'FAULT_SOLVED'
  return null
}

export function formatChannelLabel(snapshot: SharedTaskSnapshot | null): string {
  if (!snapshot) return ''
  const ch = snapshot.locked_channel === 'AMAZON_PURE_SUPPORT' ? '亚马逊纯支持' : '官方直连'
  const lang = snapshot.lang === 'en' ? 'English' : snapshot.lang === 'de' ? 'Deutsch' : '中文'
  const tags: string[] = []
  if (snapshot.variant && snapshot.variant !== 'default') tags.push(snapshot.variant)
  if (snapshot.pack && snapshot.pack !== 'default') tags.push(`包装:${snapshot.pack}`)
  if (snapshot.spec && snapshot.spec !== 'default') tags.push(`规格:${snapshot.spec}`)
  return `${ch} · ${lang}${tags.length ? ` · ${tags.join(' / ')}` : ''}`
}

export type FitChoice = 'match' | 'mismatch' | 'unclear' | 'professional' | 'already_tried'

export const fitHandoffNotes = {
  mismatch: '实物标记与适配说明不一致，尚未继续安装。',
  unclear: '耗材标记看不清，需要人工核对适配。',
  professional: '本任务需要专业人员处理，尚未自行拆装。',
  already_tried: '我已经换过耗材，指示灯仍亮，请协助判断后续处理。',
}

export function buildHandoffSummary(params: {
  snapshot: SharedTaskSnapshot | null
  modelCodeFallback: string
  task: SharedKnowledgeItem | null
  triedStepTitles: string[]
  reason: 'still_failing' | 'uncertain' | 'unknown'
}): string {
  const model = params.snapshot?.model_code || params.modelCodeFallback
  const ver = params.snapshot?.release_no ? `第 ${params.snapshot.release_no} 版` : '候选试走'
  const taskName = params.task?.payload?.title || '未选定具体任务'
  const tried = params.triedStepTitles.length ? params.triedStepTitles.join(' → ') : '暂未确认已执行步骤'
  const outcomeText =
    params.reason === 'still_failing'
      ? '按步骤操作后仍异常 / 未解决'
      : params.reason === 'uncertain'
        ? '现象看不清或不确定（未宣称完成）'
        : '不确定适用版本或需要人工协助'
  return [
    '【一物一灵 · 人工支持交接】',
    `型号：${model}（${ver}）`,
    `当前需求：${taskName}`,
    `已尝试步骤：${tried}`,
    `当前结果：${outcomeText}`,
    '备注：（可自行补充实际情况，无需强制附订单号或照片）',
  ].join('\n')
}
