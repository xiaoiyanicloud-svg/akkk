import type { GuideMaterial } from '../../types'

export interface MaterialPlacement {
  field: 'poster_url' | 'video_url' | 'instruction' | 'symptom_desc'
  index: number | 'new'
  title: string
  value: string
}

export function downloadBlob(item: GuideMaterial, blob: Blob) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = item.name
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 30000)
}
