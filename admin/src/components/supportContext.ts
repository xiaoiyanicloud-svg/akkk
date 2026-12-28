import { unsafeHandoffText } from '@shared/task-runner/guideSafety'

export type GuideScope = {
  model_id: string; entry_code: string; event_id: string; lang: 'zh'|'en'|'de'
  variant: string; pack: string; spec: string; task_ref?: string; step_id?: string; proof: string
}
type Readback = {
  product_id: string; entry_code: string; event_id: string; lang: string; variant: string
  pack: string; spec: string; locked_channel: string; audience_key: string; scope_matched: boolean
  context_ref?: string|null; step_id?: string|null; link?: string|null; restricted: boolean
  targets: { item_id: string; rev: number; ai_citable: boolean }[]
}
const required = ['model_id','entry_code','event_id','lang','variant','pack','spec','proof']
const fields = new Set([...required, 'task_ref', 'step_id'])

// 只取一条结构化记录。正文既不拼进请求，也不能覆盖服务端锁定的入口。
export function parseHandoff(text: string): GuideScope | undefined {
  const prefix = '【指南上下文】'
  const records = text.split(/\r?\n/).map(line => line.trim()).filter(line => line.startsWith(prefix))
  if (records.length !== 1 || text.split(prefix).length !== 2) return
  try {
    const record = JSON.parse(records[0].slice(prefix.length))
    if (!record || typeof record !== 'object' || Array.isArray(record)) return
    if (Object.entries(record).some(([k,v]) => !fields.has(k) || typeof v !== 'string' || !v.trim()
      || v.trim() !== v || v.length > (k === 'entry_code' ? 96 : 64) || /[\u0000-\u001f|]/.test(v)
      || unsafeHandoffText(v))) return
    if (required.some(k => !Object.hasOwnProperty.call(record,k)) || !/^[0-9a-f]{64}$/.test(record.proof)
      || !['zh','en','de'].includes(record.lang) || (record.step_id && !record.task_ref)) return
    return record as GuideScope
  } catch { return }
}

export function matchesScope(s: GuideScope, r: Readback, channel: string) {
  const same = r.product_id === s.model_id && r.event_id === s.event_id && r.entry_code === s.entry_code
    && r.scope_matched === true && r.lang === s.lang && r.pack === s.pack && r.spec === s.spec
    && r.variant === s.variant && (r.context_ref ?? undefined) === s.task_ref && (r.step_id ?? undefined) === s.step_id
    && ['STANDARD_DIRECT','AMAZON_PURE_SUPPORT'].includes(r.locked_channel)
    && r.audience_key === [r.locked_channel,s.lang,s.variant,s.pack,s.spec].join('|')
    && r.targets.every(t => t.ai_citable === true && Number.isInteger(t.rev) && (!s.task_ref || t.item_id === s.task_ref))
    && (!s.task_ref || r.targets.length === 1)
  if (!same || !r.link) return same
  if (r.restricted || channel !== 'direct' || r.locked_channel !== 'STANDARD_DIRECT' || s.task_ref) return false
  try {
    const url = new URL(r.link)
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password && !url.hash
      && url.pathname === '/g/' + encodeURIComponent(s.entry_code)
      && url.searchParams.toString() === new URLSearchParams({target:'lookup',lang:s.lang,variant:s.variant,pack:s.pack,spec:s.spec}).toString()
  } catch { return false }
}

// 同文案也可能已换依据，必须连同已核对的目标、修订和出处一起比较。
export function sameReply(a: Readback, b: Readback) {
  return JSON.stringify(a) === JSON.stringify(b)
}
