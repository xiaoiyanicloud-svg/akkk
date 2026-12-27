export type GuideEditLang = 'zh' | 'en'

export type OutlineSelection =
  | { kind: 'step'; index: number; emptyScene?: StepScene }
  | { kind: 'fault'; index: number }
  | { kind: 'spare'; index: number }
  | { kind: 'settings' }
  | { kind: 'unboxing' }

export type StepScene = 'unboxing_install' | 'daily_operation'

export function stepScene(step?: { scene?: string }): StepScene {
  return step?.scene === 'daily_operation' ? 'daily_operation' : 'unboxing_install'
}

export type AuditActionType =
  | 'enable_photo_check'
  | 'add_fault'
  | 'fix_unlinked_fault'
  | 'config_contact'
  | 'recommend_spares'
  | 'translate_en'
  | 'replace_demo_media'

export type PreviewTab = 'guide' | 'ai' | 'parts' | 'service'
export type GuidePreviewSubView = 'home' | 'unboxing' | 'step' | 'photo_check' | 'fault'

export interface PublishSummary {
  stepsCount: number
  faultsCount: number
  sparesCount: number
  passedAuditCount: number
  totalAuditCount: number
  failedChecks: Array<{ label: string; action: AuditActionType; level?: 'warning' | 'info' }>
}

export interface AuditPulseEvent {
  target: 'photo_check' | 'fault_links' | 'contact' | 'spares' | 'translate_en'
  tick: number
}

export interface CommercialFormState {
  unit_return_loss: number
  loss_confirmed_by: string
  spares: any[]
  emergency_contact: {
    label: string
    phone: string
    email: string
    note: string
  }
  service_commitments: Array<{ title: Record<string, string>; desc: Record<string, string> }>
  safety_notice_preset: 'water' | 'mech' | 'general' | 'custom'
  safety_notice_custom: Record<string, string>
}

export function readI18n(obj: Record<string, any> | null | undefined, lang: GuideEditLang): string {
  if (!obj || typeof obj !== 'object') return ''
  return typeof obj[lang] === 'string' ? obj[lang] : ''
}

export function writeI18n(
  targetObj: Record<string, any> | null | undefined,
  field: string,
  lang: GuideEditLang,
  value: string,
): void {
  if (!targetObj) return
  if (!targetObj[field] || typeof targetObj[field] !== 'object') {
    targetObj[field] = { zh: '', en: '' }
  }
  targetObj[field][lang] = value
}

export function displayI18n(
  obj: Record<string, any> | null | undefined,
  lang: GuideEditLang = 'zh',
  fallback = '',
): string {
  if (!obj) return fallback
  if (typeof obj === 'string') return obj
  return obj[lang] || obj.zh || obj.en || fallback
}
