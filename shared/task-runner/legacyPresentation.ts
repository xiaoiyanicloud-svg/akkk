// 已有步骤全都提供了时长，才合计展示。未提供时只显示实际步数。
export function stepSummary(steps: ReadonlyArray<{ estimated_mins?: unknown }>, lang: string) {
  const n = steps.length
  const count = lang === 'zh' ? '共 ' + n + ' 步'
    : lang === 'de' ? n + (n === 1 ? ' Schritt' : ' Schritte') : n + (n === 1 ? ' step' : ' steps')
  if (!n || steps.some(step => !Number.isInteger(step.estimated_mins) || Number(step.estimated_mins) < 1)) return count
  const minutes = steps.reduce((total, step) => total + Number(step.estimated_mins), 0)
  return count + (lang === 'zh' ? ' · 约 ' + minutes + ' 分钟' : lang === 'de' ? ' · ca. ' + minutes + ' Min.' : ' · ~' + minutes + ' min')
}

// 提问示例只引用本批次已有的标题。没有标题时保留自由输入。
export function guidePrompts(faults: string[], steps: string[]) {
  const labels = [faults[0], steps[0], ...faults.slice(1), ...steps.slice(1)]
  return Array.from(new Set(labels.map(text => text?.trim()).filter(Boolean))).slice(0, 3)
}

export function contactSeller(lang: string) {
  if (lang === 'de') return 'Öffnen Sie Ihre Bestellung und kontaktieren Sie den Verkäufer. Bei einem Geschenk kann die bestellende Person helfen.'
  if (lang === 'en') return 'Open your original order to contact the seller. If it was a gift, ask the buyer to contact the seller.'
  return '请在原购买平台打开订单，联系店铺客服。若由他人代购，可请下单人代问。'
}

export function serviceButton(lang: string) {
  return lang === 'zh' ? '联系购买店铺' : lang === 'de' ? 'Händler kontaktieren' : 'Contact seller'
}

// 明确采用的行业提示才使用对应文案。渲染端不按名称、机型编码或图片路径推断行业。
const notices = {
  zh: {
    water: '拆装水路接口与更换滤芯前请务必先断电、关紧进水角阀，防止带压喷水或漏电风险。',
    mech: '拆装油路/管线前请务必先断电停机待机身冷却，严禁私自拆解锂电池或改装强电电路。',
    general: '请遵循本款产品的安全说明。如实物与指南不符或无法判断，请先停止操作，联系店铺核实。',
  },
  en: {
    water: 'Always turn off power and shut the inlet valve before removing water tubes or cartridges.',
    mech: 'Always disconnect power and let the unit cool down before servicing lines. Never disassemble battery packs or modify mains wiring.',
    general: 'Follow the safety instructions for your model. If unsure, stop and contact the seller.',
  },
  de: {
    water: 'Vor dem Ausbau von Wasserleitungen oder Filterpatronen Strom und Wasserzufuhr abschalten.',
    mech: 'Vor Arbeiten an Leitungen Gerät vom Strom trennen und abkühlen lassen. Akkus niemals zerlegen. Netzleitungen nicht verändern.',
    general: 'Beachten Sie die Sicherheitshinweise für Ihr Modell. Bei Unklarheiten stoppen und den Händler fragen.',
  },
}

export function safetyNotice(product: {
  safety_notice_preset?: string | null
  safety_notice_custom?: Record<string, string> | null
} | null | undefined, lang: string) {
  const language = lang === 'zh' || lang === 'de' ? lang : 'en'
  const preset = product?.safety_notice_preset
  if (preset === 'custom') {
    const notice = product?.safety_notice_custom?.[language]?.trim()
    if (notice) return notice
  }
  return notices[language][preset === 'water' || preset === 'mech' ? preset : 'general']
}
