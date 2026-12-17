import type { H5EventType } from '../types/guide'
import { apiRecordH5Event } from './api'

export function trackH5Event(
  modelId: string | undefined | null,
  eventType: H5EventType,
  faultId?: string | null,
) {
  if (!modelId) return
  apiRecordH5Event({
    model_id: modelId,
    event_type: eventType,
    fault_id: faultId || null,
  }).catch(() => {
    // non-blocking telemetry
  })
}
