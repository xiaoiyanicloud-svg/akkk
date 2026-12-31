import { computed, ref, watch } from 'vue'
import { gText } from './guideI18n'
type PhotoRef = { photo_url: string }

// 试走媒体须用商家凭据取回。图片加载且解码完成后才允许用户确认。
export function usePanelPictures(
  panels: () => PhotoRef[],
  trial: boolean,
  loadPrivateImage?: (url: string, signal: AbortSignal) => Promise<Blob>,
) {
  const urls = computed(() => JSON.stringify([...new Set(panels().map(p => p.photo_url).filter(Boolean))]))
  const pictures = ref<Record<string, string>>({})
  const attempt = ref(0)
  watch([urls, attempt], ([serialized], _, onCleanup) => {
    const controller = new AbortController()
    const { signal } = controller
    const local = new Set<string>()
    pictures.value = {}
    onCleanup(() => {
      controller.abort()
      local.forEach(url => URL.revokeObjectURL(url))
    })
    const load = async (path: string) => {
      try {
        const url = new URL(path, window.location.origin)
        const prefix = trial ? '/api/v1/merchant/products/' : '/api/h5/models/'
        if (url.origin !== window.location.origin || !url.pathname.startsWith(prefix)) {
          throw new Error(gText('图片地址不属于当前指南', 'Image URL does not belong to this guide'))
        }
        let blob: Blob
        if (trial) {
          if (!loadPrivateImage) throw new Error(gText('请在试走会话内查看', 'Open within a trial session'))
          blob = await loadPrivateImage(path, signal)
        } else {
          const response = await fetch(path, { signal, cache: 'no-store', redirect: 'error' })
          if (!response.ok) throw new Error(gText('暂时无法读取图片', 'Unable to load image'))
          blob = await response.blob()
        }
        if (signal.aborted) return
        const src = URL.createObjectURL(blob)
        local.add(src)
        const image = new Image()
        image.src = src
        await image.decode()
        if (!signal.aborted) pictures.value[path] = src
      } catch {
        if (!signal.aborted) pictures.value[path] = ''
      }
    }
    for (const path of JSON.parse(serialized) as string[]) void load(path)
  }, { immediate: true })
  return {
    photo: (panel: PhotoRef) => pictures.value[panel.photo_url],
    failed: (panel: PhotoRef) => !panel.photo_url || pictures.value[panel.photo_url] === '',
    image: (url?: string) => url ? pictures.value[url] : undefined,
    retry: () => { attempt.value++ },
  }
}
