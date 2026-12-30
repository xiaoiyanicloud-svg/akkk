import { onBeforeUnmount, reactive, watch } from 'vue'
import { useMessage } from 'naive-ui'
import { apiUploadMedia, apiUploadVideo } from '../../utils/api'

export type EditorUpload = ReturnType<typeof useEditorUpload>

// 旧版编辑器的展示副本只绑定到发起上传时的对象。原件仍单独留在收件箱。
export function useEditorUpload(context: () => unknown, blocked: () => boolean) {
  const message = useMessage()
  let pending: AbortController | undefined
  function cancel() {
    pending?.abort()
  }
  watch(context, cancel, { flush: 'sync' })
  onBeforeUnmount(cancel)
  const state = reactive({
    slot: '', percent: 0, name: '', cancel,
    async send(event: Event, slot: string, current: () => boolean, apply: (url: string) => void) {
      const input = event.target as HTMLInputElement
      const file = input.files?.[0]
      input.value = ''
      if (!file) return
      if (pending || blocked()) {
        message.warning('请先完成当前上传或保存，再选择文件')
        return
      }
      const video = slot === 'video'
      if (video ? !/\.(?:mp4|mov|webm)$/i.test(file.name) : !/\.(?:jpe?g|png|webp|heic|heif)$/i.test(file.name)) {
        message.warning(video ? '请选择 MP4、MOV 或 WebM 短片' : '请选择 JPG、PNG、WebP 或 HEIC 图片')
        return
      }
      const limit = video ? 15 : 10
      if (!file.size || file.size > limit * 1024 * 1024) {
        message.warning((video ? '短片' : '图片') + '不能为空，最大 ' + limit + ' MiB')
        return
      }
      const transfer = new AbortController()
      pending = transfer
      state.slot = slot
      state.percent = 0
      state.name = file.name
      try {
        const request = video ? apiUploadVideo : apiUploadMedia
        const result = await request(file, {
          signal: transfer.signal,
          progress: n => { state.percent = n },
        })
        if (transfer.signal.aborted || !current()) {
          message.warning('原位置已变化，未使用本次上传的文件。')
          return
        }
        apply(result.url)
        if (result.note) message.info(result.note)
        message.success('已带入本次编辑，请核对后保存草稿')
      } catch (error) {
        if (transfer.signal.aborted) message.info('已取消上传，原稿未改动。')
        else message.error(error instanceof Error ? error.message : '上传失败，请重新选择文件')
      } finally {
        pending = undefined
        state.slot = state.name = ''
      }
    },
  })
  return state
}
