import type { H5ClaimTicket, LangCode } from '../types/guide'

/**
 * Synchronous clipboard copy helper safe for iOS Safari & WeChat WebView.
 * NEVER precede this with `await` inside a click handler or iOS will reject clipboard access.
 */
export function copyTextSync(text: string): boolean {
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      // Fire without awaiting synchronously so gesture remains intact; fallback still runs if unsupported
      navigator.clipboard.writeText(text).catch(() => {})
    }
  } catch {
    // ignore async errors and run synchronous textarea selection fallback below
  }

  try {
    const textarea = document.createElement('textarea')
    textarea.value = text
    textarea.setAttribute('readonly', '')
    textarea.style.position = 'fixed'
    textarea.style.top = '-9999px'
    textarea.style.left = '-9999px'
    document.body.appendChild(textarea)
    textarea.select()
    textarea.setSelectionRange(0, textarea.value.length)
    const ok = document.execCommand('copy')
    document.body.removeChild(textarea)
    return ok
  } catch {
    return false
  }
}

export function formatSupportCopyScript(
  claim: H5ClaimTicket,
  modelName: string,
  lang: LangCode,
): string {
  const spareLabel =
    claim.part_name ||
    (lang === 'zh' ? '详见实拍图配件' : lang === 'de' ? 'Ersatzteil (siehe Foto)' : 'Part shown in photo')

  if (lang === 'zh') {
    return `【官方扫码自检】机型：${modelName}，配件：${spareLabel}，口令：${claim.code}。请帮我核实处理方式和费用。`
  }
  if (lang === 'de') {
    return `[Offizieller Selbstcheck] Modell: ${modelName}, Ersatzteil: ${spareLabel}, Service-Code: ${claim.code}. Bitte prüfen Sie die nächsten Schritte und mögliche Kosten.`
  }
  return `[Official Self-Check] Model: ${modelName}, Part: ${spareLabel}, Support Code: ${claim.code}. Please confirm the next steps and any costs.`
}
