import type { GuideStep } from '../types/guide'

const preloaded = new Set<string>()

/**
 * Silently preload the N+1 step poster diagram & audio so weak-network kitchens
 * (e.g. under-sink steel cabinets) flip to the next step with 0ms spinner.
 */
export function preloadNextStep(steps: GuideStep[], currentIndex: number, lang: string) {
  const next = steps[currentIndex + 1]
  if (!next) return

  if (next.poster_url && !preloaded.has(next.poster_url)) {
    preloaded.add(next.poster_url)
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.src = next.poster_url
  }

  const audioUrl = next.voice_url?.[lang] || next.voice_url?.en
  if (audioUrl && !preloaded.has(audioUrl)) {
    preloaded.add(audioUrl)
    fetch(audioUrl, { mode: 'cors' }).catch(() => {})
  }
}
