import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { closeToast, showToast } from 'vant'
import { useGuideStore } from '../stores/useGuideStore'
import { apiRecordH5Event } from './api'

// 每次实际操作只发一份结果。当前页面网络异常可用原键重试，换批次时不消费旧响应。
export function useLegacyOutcome(context: () => string) {
  const route = useRoute()
  const store = useGuideStore()
  const saving = ref(false)
  let generation = 0
  let requestKey = ''
  let recorded = false
  watch([() => store.product?.product_id, () => store.activeGuideId, () => store.activeBatch?.result_ref, () => store.selectedSpec, context], () => {
    generation++
    requestKey = ''
    saving.value = recorded = false
  })
  async function record(event: 'INSTALL_DONE' | 'FAULT_SOLVED', fault?: string | null) {
    const product = store.product
    if (!product || saving.value) return false
    if (recorded || route.query.demo === '1' || route.query.preview === '1') return true
    const start = generation
    saving.value = true
    try {
      const batchRef = store.activeBatch?.result_ref
      if (!batchRef) throw new Error('Current batch unavailable')
      if (!requestKey) {
        requestKey = 'legacy_' + Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('')
      }
      const result = await apiRecordH5Event({
        model_id: product.product_id, event_type: event, fault_id: fault || null,
        entry_code: typeof route.query.entry === 'string' ? route.query.entry : undefined,
        task_ref: batchRef, spec: store.selectedSpec || null,
        client_event_id: requestKey, result_basis: 'user_explicit_confirmed',
      })
      if (start !== generation) return false
      if (!result.id || result.client_event_id !== requestKey || result.task_ref !== batchRef || result.event_type !== event) throw new Error('result not confirmed')
      closeToast()
      recorded = true
      return true
    } catch {
      if (start === generation) showToast(store.lang === 'zh' ? '没有收到确认，请联网后重试或重新扫码核对当前版本' :
        store.lang === 'de' ? 'Keine Bestätigung. Bitte erneut versuchen oder neu scannen.' : 'No confirmation. Retry online or scan again.')
      return false
    } finally {
      if (start === generation) saving.value = false
    }
  }
  return { saving, record }
}
