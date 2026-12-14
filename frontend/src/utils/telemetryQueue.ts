import type { SceneMode } from '../types/guide'

interface PendingEvent {
  scene: SceneMode
  step_id?: string
  event_type: string
}

const queue: PendingEvent[] = []
let timer: number | null = null
let activeToken = ''

export function setTelemetryToken(token: string) {
  activeToken = token
}

export function trackEvent(scene: SceneMode, eventType: string, stepId?: string) {
  queue.push({ scene, event_type: eventType, step_id: stepId })
  if (queue.length >= 8) {
    flushTelemetry()
  } else if (timer === null) {
    timer = window.setTimeout(() => flushTelemetry(), 4000)
  }
}

export function flushTelemetry() {
  if (timer !== null) {
    clearTimeout(timer)
    timer = null
  }
  if (!queue.length || !activeToken) return
  const batch = queue.splice(0, queue.length)
  fetch('/api/v1/events/batch', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${activeToken}`,
    },
    body: JSON.stringify({ events: batch }),
    keepalive: true,
  }).catch(() => {})
}

if (typeof document !== 'undefined') {
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') {
      flushTelemetry()
    }
  })
}
