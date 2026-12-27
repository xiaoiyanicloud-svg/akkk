<template>
  <dialog ref="dialog" aria-labelledby="file-name" @cancel.prevent="close" @click.self="close">
    <div class="preview">
      <header>
        <h2 id="file-name">{{ item.name }}</h2>
        <button aria-label="关闭预览" :disabled="applying" @click="close"><X :size="18" /></button>
      </header>
      <section class="ak-scroll">
        <p v-if="loading" role="status">正在读取原件…</p>
        <template v-else-if="blob">
          <img v-if="isImage" :src="url" :alt="item.name" />
          <video v-else-if="isVideo" :src="url" controls playsinline @loadedmetadata="onVideoMetadata" @error="unplayable = true" />
          <iframe v-else-if="item.media_type === 'application/pdf'" :src="url" title="PDF 预览" />
          <pre v-else-if="isText">{{ text }}</pre>
          <p v-else>请下载原件，在 Word 中查看这份文档。</p>
          <p v-if="isVideo && videoDuration > 15" class="duration-warn">
            该视频共 {{ Math.round(videoDuration) }} 秒，转码上线时仅保留前 15 秒，请确认关键动作在前 15 秒内。
          </p>
          <p v-if="unplayable">浏览器无法播放此视频，可下载原件查看。</p>
          <p v-if="isText && truncated">仅显示前 20,000 字，下载可查看全文。</p>
          <div v-if="placing" class="placement">
            <label for="material-target">选择要使用这份资料的{{ isFault ? '故障卡' : '步骤' }}</label>
            <select id="material-target" v-model="target" :disabled="applying">
              <option value="" disabled>请选择</option>
              <option v-for="entry in targets" :key="entry.index" :value="entry.index">{{ entry.label }}</option>
              <option value="new">＋ 新建{{ newLabel }}</option>
            </select>
            <p v-if="target !== ''">{{ placementHint }}</p>
            <p v-if="isImage || isVideo">确认后将生成可通过链接访问的指南素材，请先确认不含内部信息。</p>
          </div>
        </template>
        <p v-if="error" role="alert" class="text-red-700">{{ error }}</p>
      </section>
      <footer v-if="blob">
        <button :disabled="applying" @click="downloadBlob(item, blob)"><Download :size="15" />下载原件</button>
        <template v-if="placing">
          <button :disabled="applying" @click="placing = false">取消</button>
          <button class="primary" :disabled="target === '' || applying" @click="apply">
            {{ applying ? '处理中…' : '确认并进入编辑' }}
          </button>
        </template>
        <template v-else>
          <button v-if="isText && !truncated && text.trim()" class="ai-btn" @click="emit('sendToAi', text)">
            <Sparkles :size="14" />送入 AI 解析
          </button>
          <button v-if="canApply" class="primary" @click="startPlacement">
            {{ isFault ? '用于故障卡' : '用于指南步骤' }}
          </button>
        </template>
      </footer>
    </div>
  </dialog>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Download, Sparkles, X } from 'lucide-vue-next'
import { ApiError, apiUploadMedia, apiUploadVideo, type guideMaterialsApi } from '../../utils/api'
import type { GuideMaterial } from '../../types'
import { downloadBlob, type MaterialPlacement } from './materials'
import { stepScene } from './types'

const props = defineProps<{
  item: GuideMaterial
  content: Record<string, any> | null
  api: ReturnType<typeof guideMaterialsApi>
}>()
const emit = defineEmits<{ close: []; apply: [placement: MaterialPlacement]; sendToAi: [text: string] }>()
const dialog = ref<HTMLDialogElement>()
const loading = ref(true)
const applying = ref(false)
const placing = ref(false)
const unplayable = ref(false)
const videoDuration = ref(0)
function onVideoMetadata(event: Event) {
  const el = event.target as HTMLVideoElement
  videoDuration.value = Number.isFinite(el.duration) ? el.duration : 0
}
const target = ref<MaterialPlacement['index'] | ''>('')
const error = ref('')
const blob = ref<Blob>()
const url = ref('')
const text = ref('')
const truncated = ref(false)
const isImage = props.item.media_type.startsWith('image/')
const isVideo = props.item.media_type.startsWith('video/')
const isText = props.item.media_type === 'text/plain'
const isFault = props.item.category === 'troubleshooting'
const newLabel = isFault ? '故障卡' : props.item.category === 'operation' ? '保养步骤' : '安装步骤'
const canApply = computed(() => props.content && props.item.category !== 'manual' &&
  ((isText && !truncated.value) || (!isFault && (isImage || isVideo))))
let disposed = false

const targets = computed(() => {
  if (isFault) {
    return (props.content?.fault_cards || []).map((fault: any, index: number) => ({
      index, label: fault.symptom_title?.zh || fault.error_code || fault.fault_id,
    }))
  }
  const scene = props.item.category === 'operation' ? 'daily_operation' : 'unboxing_install'
  return (props.content?.steps || []).flatMap((step: any, index: number) =>
    stepScene(step) === scene ? [{ index, label: step.title?.zh || step.title?.en || step.step_id }] : [],
  )
})

function startPlacement() {
  target.value = targets.value.length ? '' : 'new'
  placing.value = true
}

const placementHint = computed(() => {
  if (target.value === 'new') {
    return `将用文件名作为${newLabel}标题，请在编辑器中核对并补全内容。${isVideo ? '转码时仅保留前 15 秒。' : ''}`
  }
  if (isImage) return '将替换这一步的图解，并清空旧图上的热点。请在编辑器中核对后保存。'
  if (isVideo) return '将替换这一步的微视频。转码时仅保留前 15 秒。'
  return isFault ? '将替换这张故障卡的中文现象说明。' : '将替换这一步的中文操作说明。'
})

function close() {
  if (!applying.value) emit('close')
}

async function apply() {
  if (applying.value || target.value === '' || !blob.value) return
  applying.value = true
  error.value = ''
  try {
    const destination = { index: target.value, title: props.item.name.replace(/\.[^.]+$/, '') }
    if (isText) {
      emit('apply', { ...destination, field: isFault ? 'symptom_desc' : 'instruction', value: text.value })
      return
    }
    const file = new File([blob.value], props.item.name, { type: props.item.media_type })
    const result = isVideo ? await apiUploadVideo(file) : await apiUploadMedia(file)
    if (!disposed) emit('apply', { ...destination, field: isVideo ? 'video_url' : 'poster_url', value: result.url })
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '处理失败，请检查网络并重试'
  } finally {
    applying.value = false
  }
}

onMounted(async () => {
  dialog.value?.showModal()
  try {
    const file = await props.api.download(props.item)
    if (disposed) return
    blob.value = file
    if (isText) {
      const raw = await file.text()
      text.value = raw.slice(0, 20000)
      truncated.value = raw.length > 20000
    } else {
      url.value = URL.createObjectURL(file)
    }
  } catch (err) {
    error.value = err instanceof ApiError ? err.message : '读取失败，请检查网络后重试'
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  disposed = true
  if (url.value) URL.revokeObjectURL(url.value)
})
</script>

<style scoped>
dialog { width: min(680px, 94vw); margin: auto; padding: 0; border: 1px solid #EAECF0; border-radius: 14px; color: #111827; }
dialog::backdrop { background: rgb(17 24 39 / 44%); }
.preview { display: flex; flex-direction: column; max-height: 88dvh; font-size: 13px; }
header, footer { padding: 10px 18px; display: flex; align-items: center; gap: 10px; }
header { border-bottom: 1px solid #EAECF0; }
h2 { font-size: 15px; font-weight: 600; margin-right: auto; overflow-wrap: anywhere; }
footer { flex-wrap: wrap; border-top: 1px solid #EAECF0; }
footer button:first-child { margin-right: auto; }
button { cursor: pointer; min-height: 40px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }
button:disabled { opacity: .5; cursor: default; }
.primary { background: #111827; color: white; padding: 0 14px; border-radius: 8px; }
.ai-btn { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; padding: 0 12px; border-radius: 8px; font-weight: 500; }
.duration-warn { margin-top: 10px; padding: 8px 12px; border-radius: 8px; background: #FFFBEB; border: 1px solid #FDE68A; color: #92400E; font-size: 12px; }
section { padding: 18px; overflow: auto; }
img, video, iframe { max-height: 55dvh; max-width: 100%; margin: auto; }
iframe { height: 55dvh; width: 100%; border: none; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; font: inherit; line-height: 1.85; }
.placement { margin-top: 18px; display: grid; gap: 8px; }
select { width: 100%; min-width: 0; padding: 10px; border: 1px solid #EAECF0; border-radius: 8px; }
.placement p { color: #4B5563; }
</style>
