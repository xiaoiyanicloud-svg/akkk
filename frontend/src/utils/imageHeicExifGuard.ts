export interface ImageGuardResult {
  ok: boolean
  reason?: 'TOO_DARK' | 'TOO_BLURRY' | 'DECODE_PASS_THROUGH'
  luma?: number
  laplacianVar?: number
  fileToUpload: File
  previewDataUrl?: string
}

/**
 * 0-Token client-side photo quality guard:
 * 1) Automatically handles EXIF orientation via createImageBitmap({ imageOrientation: 'from-image' })
 * 2) Checks mean brightness (<38 = dark cabinet prompt) & Laplacian variance (<65 = blurry retake)
 * 3) Compresses to <=1280px JPEG (<250KB)
 * 4) If old WebView cannot decode .heic/.heif natively, passes original file straight through to backend pillow-heif
 */
export async function guardAndCompressImage(file: File): Promise<ImageGuardResult> {
  const isHeic =
    /\.(heic|heif)$/i.test(file.name) ||
    file.type === 'image/heic' ||
    file.type === 'image/heif'

  let bitmap: ImageBitmap | null = null
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
  } catch {
    if (isHeic) {
      return {
        ok: true,
        reason: 'DECODE_PASS_THROUGH',
        fileToUpload: file,
      }
    }
    // Fallback HTMLImageElement decode
    bitmap = await decodeViaImgElement(file)
  }

  if (!bitmap) {
    return { ok: true, reason: 'DECODE_PASS_THROUGH', fileToUpload: file }
  }

  // Analysis canvas (256px wide for fast O(1) mobile check)
  const aW = 256
  const aH = Math.max(128, Math.round((bitmap.height / bitmap.width) * aW))
  const aCanvas = document.createElement('canvas')
  aCanvas.width = aW
  aCanvas.height = aH
  const aCtx = aCanvas.getContext('2d')!
  aCtx.drawImage(bitmap, 0, 0, aW, aH)
  const { data } = aCtx.getImageData(0, 0, aW, aH)

  const gray = new Float32Array(aW * aH)
  let sumLuma = 0
  for (let i = 0, p = 0; i < data.length; i += 4, p++) {
    const y = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2]
    gray[p] = y
    sumLuma += y
  }
  const meanLuma = sumLuma / gray.length

  // Discrete Laplacian variance on interior pixels
  let sumLap = 0
  let sumLapSq = 0
  let count = 0
  for (let y = 1; y < aH - 1; y++) {
    for (let x = 1; x < aW - 1; x++) {
      const idx = y * aW + x
      const lap =
        gray[idx - aW] + gray[idx + aW] + gray[idx - 1] + gray[idx + 1] - 4 * gray[idx]
      sumLap += lap
      sumLapSq += lap * lap
      count++
    }
  }
  const meanLap = sumLap / Math.max(count, 1)
  const lapVar = sumLapSq / Math.max(count, 1) - meanLap * meanLap

  if (meanLuma < 38) {
    bitmap.close()
    return { ok: false, reason: 'TOO_DARK', luma: meanLuma, laplacianVar: lapVar, fileToUpload: file }
  }

  if (lapVar < 65) {
    bitmap.close()
    return { ok: false, reason: 'TOO_BLURRY', luma: meanLuma, laplacianVar: lapVar, fileToUpload: file }
  }

  // Compress to <= 1280px JPEG
  const scale = Math.min(1, 1280 / Math.max(bitmap.width, bitmap.height))
  const outW = Math.max(1, Math.round(bitmap.width * scale))
  const outH = Math.max(1, Math.round(bitmap.height * scale))
  const outCanvas = document.createElement('canvas')
  outCanvas.width = outW
  outCanvas.height = outH
  const outCtx = outCanvas.getContext('2d')!
  outCtx.drawImage(bitmap, 0, 0, outW, outH)
  bitmap.close()

  const blob: Blob = await new Promise((resolve) =>
    outCanvas.toBlob((b) => resolve(b || file), 'image/jpeg', 0.82),
  )
  const compressed = new File([blob], file.name.replace(/\.\w+$/, '.jpg'), {
    type: 'image/jpeg',
  })
  return {
    ok: true,
    luma: meanLuma,
    laplacianVar: lapVar,
    fileToUpload: compressed,
    previewDataUrl: outCanvas.toDataURL('image/jpeg', 0.82),
  }
}

function decodeViaImgElement(file: File): Promise<ImageBitmap | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = async () => {
      try {
        const bm = await createImageBitmap(img)
        URL.revokeObjectURL(url)
        resolve(bm)
      } catch {
        URL.revokeObjectURL(url)
        resolve(null)
      }
    }
    img.onerror = () => {
      URL.revokeObjectURL(url)
      resolve(null)
    }
    img.src = url
  })
}
