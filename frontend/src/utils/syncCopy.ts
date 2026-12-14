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
