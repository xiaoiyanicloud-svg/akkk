import { authFetch } from '../../utils/api'
import type { MaterialCategory, PublicationDTO, RequiredTrialDTO } from '../../types'
import type { SharedTaskSnapshot } from '@shared/task-runner/taskRunnerModel'

export type Duty = 'tech' | 'after_sales'
export type DeskSection = MaterialCategory | 'home' | 'source' | 'edit' | 'receipt' | 'release' | 'history' | 'coach'
export type EvidenceSelection = { key: string, photo: string, device: string, rev: number }
export type EvidenceLine = { key:string, line:number, raw:string, source: LookupSource, cells:string[] }
export const lookupKey = () => crypto.randomUUID?.() || 'look_' + Date.now() + '_' + Math.random().toString(36).slice(2)
export interface LookupSource {
  binding_id: string
  grant_rev: number
  name: string
  kind: 'image' | 'text'
  lines: Record<string, string>
  source_version_id: string
  display_allowed: boolean
}
export interface LookupReceipt {
  binding_id: string
  line: number
  person: string
  text: string
}
export interface LookupRow {
  item_id: string
  rev: number
  variant: string
  audience_key: string
  marking: string
  table_id: string
  line: number
  photo_id: string
  device_id: string | null
  tech?: LookupReceipt | null
  service?: LookupReceipt | null
  deferred_service?: LookupReceipt | null
  targets: Record<string, { item_id: string, rev: number }>
}
export interface Studio {
  channel: string
  state_event_id: string | null
  sources: LookupSource[]
  drafts: LookupRow[]
  online: LookupRow[]
}
const path = (id: string) => `/api/v1/merchant/products/${encodeURIComponent(id)}`
const post = <T>(url: string, payload: object) => authFetch<T>(url, {
  method: 'POST', cache: 'no-store',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(payload),
})
export const getStudio = (id: string) => authFetch<Studio>(path(id) + '/lookups', { cache: 'no-store' })
export const saveRow = (id: string, data: {
  request_key: string, expected_rev: number, variant: string, table_id: string, line: number, photo_id: string, device_id: string | null
}) => post<LookupRow>(path(id) + '/lookups', data)
export const recordReply = (id: string, item: string, data: {
  request_key: string, expected_rev: number, duty: Duty, binding_id: string, line: number,
  action: 'approve' | 'withdraw', confirmed_display: boolean, confirmed_summary: boolean
}) => post<LookupRow>(path(id) + '/lookups/' + encodeURIComponent(item) + '/review', data)

export const chooseScope = (id: string, row: LookupRow, include: boolean, key: string) =>
  post<LookupRow>(path(id) + '/lookups/' + encodeURIComponent(row.item_id) + '/scope',
    { request_key:key, expected_rev:row.rev, include_service:include })

export const publicationReceipt = (id: string, key: string) =>
  authFetch<PublicationDTO>(path(id) + '/publications/receipts/' + encodeURIComponent(key), { cache: 'no-store' })

export const trialLookupEvent = (id: string, snapshot: string, session: string,
  event_type: 'select_panel' | 'read_answer' | 'report_failed' | 'lookup_handoff', payload: object) =>
  post<{ trial_view?: SharedTaskSnapshot, progress: Record<string, unknown> }>(
    path(id) + '/candidates/' + encodeURIComponent(snapshot) + '/trial-sessions/' + encodeURIComponent(session) +
      '/events', { event_type, payload })

export function trialLabel(tc: RequiredTrialDTO): string {
  switch (String(tc.path_kind)) {
    case 'guide_success':
    case 'guide_read': return '查看并核对 · ' + tc.task_title
    case 'guide_handoff': return '未解决，交给店铺 · ' + tc.task_title
    case 'guide_question': return '试问 · ' + ((tc as {question?:string}).question || tc.task_title)
    case 'lookup_answer': return '查完整盒标 · ' + tc.audience_key.split('|')[2]
    case 'lookup_unknown': return '无法辨认 · 交给客服'
    case 'lookup_failed': return '已查仍亮 · 交给客服'
    case 'success': return '成功路径 · ' + tc.task_title
    case 'handoff': return '失败交接 · ' + tc.task_title
    default: return '范围辨识 · ' + tc.task_title
  }
}

export function trialSubtitle(tc: RequiredTrialDTO): string {
  switch (String(tc.path_kind)) {
    case 'guide_success':
    case 'guide_read': return '核对正文步骤与完成结果'
    case 'guide_handoff': return '验证未解决时能否顺畅交给店铺'
    case 'guide_question':
      return tc.expected_terminal === 'handoff'
        ? '验证缺少依据时只交由店铺核实'
        : '验证小灵按本版依据准确答复'
    case 'lookup_answer': return '确认盒标对应完整结果'
    case 'lookup_unknown': return '验证无法辨认时转人工核实'
    case 'lookup_failed': return '验证排查后仍未解决时转人工'
    case 'success': return '完整走通操作并核对结果'
    case 'handoff': return '确认失败后交接信息完整'
    default: return '核对适用范围辨识流程'
  }
}

