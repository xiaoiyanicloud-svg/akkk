export interface ImageGuardResult {
  ok: boolean
  reason?: 'TOO_DARK' | 'TOO_BLURRY' | 'DECODE_PASS_THROUGH'
  luma?: number
  laplacianVar?: number
  fileToUpload: File
  previewDataUrl?: string
}

const MAX_UPLOAD_BYTES = 500 * 1024

export async function compressCanvasToJpegFile(
  sourceCanvas: HTMLCanvasElement,
  filename: string,
  maxBytes = MAX_UPLOAD_BYTES,
): Promise<{ file: File; dataUrl: string }> {
  let canvas = sourceCanvas
  let qualityList = [0.82, 0.72, 0.6, 0.48, 0.38]

  let bestBlob: Blob | null = null
  let bestCanvas = canvas

  for (let pass = 0; pass < 4; pass++) {
    for (const q of qualityList) {
      const blob: Blob | null = await new Promise((resolve) =>
        canvas.toBlob((b) => resolve(b), 'image/jpeg', q),
      )
      if (!blob) continue
      bestBlob = blob
      bestCanvas = canvas
      if (blob.size <= maxBytes) {
        const outFile = new File([blob], filename, { type: 'image/jpeg' })
        return { file: outFile, dataUrl: bestCanvas.toDataURL('image/jpeg', q) }
      }
    }
    const nextW = Math.max(320, Math.round(canvas.width * 0.8))
    const nextH = Math.max(240, Math.round(canvas.height * 0.8))
    if (nextW === canvas.width && nextH === canvas.height) break
    const resized = document.createElement('canvas')
    resized.width = nextW
    resized.height = nextH
    const rCtx = resized.getContext('2d')!
    rCtx.drawImage(canvas, 0, 0, nextW, nextH)
    canvas = resized
    qualityList = [0.72, 0.56, 0.42]
  }

  const finalBlob =
    bestBlob ||
    (await new Promise<Blob>((resolve) =>
      bestCanvas.toBlob((b) => resolve(b || new Blob()), 'image/jpeg', 0.4),
    ))
  return {
    file: new File([finalBlob], filename, { type: 'image/jpeg' }),
    dataUrl: bestCanvas.toDataURL('image/jpeg', 0.5),
  }
}

/**
 * 0-Token client-side photo quality guard:
 * 1) Automatically handles EXIF orientation via createImageBitmap({ imageOrientation: 'from-image' })
 * 2) Checks mean brightness (<38 = dark cabinet prompt) & Laplacian variance (<65 = blurry retake)
 * 3) Compresses to <=1280px JPEG (<=500KB)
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

  // Compress to <= 1280px JPEG & <= 500KB
  const scale = Math.min(1, 1280 / Math.max(bitmap.width, bitmap.height))
  const outW = Math.max(1, Math.round(bitmap.width * scale))
  const outH = Math.max(1, Math.round(bitmap.height * scale))
  const outCanvas = document.createElement('canvas')
  outCanvas.width = outW
  outCanvas.height = outH
  const outCtx = outCanvas.getContext('2d')!
  outCtx.drawImage(bitmap, 0, 0, outW, outH)
  bitmap.close()

  const outName = file.name.replace(/\.\w+$/, '.jpg') || 'upload.jpg'
  const { file: compressed, dataUrl } = await compressCanvasToJpegFile(outCanvas, outName)
  return {
    ok: true,
    luma: meanLuma,
    laplacianVar: lapVar,
    fileToUpload: compressed,
    previewDataUrl: dataUrl,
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
