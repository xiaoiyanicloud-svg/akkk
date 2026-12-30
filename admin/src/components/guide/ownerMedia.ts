import { watch, type ObjectDirective } from 'vue'
import { useAuthStore } from '../../stores/useAuthStore'
import { apiLoadEditorMedia } from '../../utils/api'

type Media = HTMLImageElement | HTMLVideoElement
const dispose = new WeakMap<Media, () => void>()

function clear(element: Media) {
  dispose.get(element)?.()
  dispose.delete(element)
  element.removeAttribute('src')
  element.removeAttribute('data-unavailable')
}

function show(element: Media, value?: string) {
  clear(element)
  if (!value) return
  if (!value.startsWith('/cdn/merchant/')) {
    element.src = value
    return
  }
  const auth = useAuthStore()
  // 旧版编辑页只取本店授权副本。短期地址仅放在元素上，不能随草稿或导出保存。
  const stop = watch(() => auth.token, (token, _, onCleanup) => {
    element.removeAttribute('src')
    if (!token) return
    let local = ''
    const controller = new AbortController()
    onCleanup(() => {
      controller.abort()
      if (local) URL.revokeObjectURL(local)
    })
    void apiLoadEditorMedia(value, controller.signal).then(blob => {
      if (controller.signal.aborted || token !== auth.token) return
      local = URL.createObjectURL(blob)
      element.removeAttribute('data-unavailable')
      element.src = local
    }).catch(() => {
      if (!controller.signal.aborted) {
        element.dataset.unavailable = 'true'
        element.dispatchEvent(new Event('error'))
      }
    })
  }, { immediate: true })
  dispose.set(element, stop)
}

export const vOwnerMedia: ObjectDirective<Media, string | undefined> = {
  mounted: (element, binding) => show(element, binding.value),
  updated: (element, binding) => {
    if (binding.oldValue !== binding.value) show(element, binding.value)
  },
  beforeUnmount: clear,
}
