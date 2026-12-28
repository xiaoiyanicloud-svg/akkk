// 图片只在此页内存比较，不上传、不持久化。宁可拒认，也不对遮挡、斜拍或相近面板给出猜测。
export async function compareGuidePhoto(file: File, candidates: { variant: string; src: string }[]) {
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 8 * 1024 * 1024) return
  const normalized = (img: CanvasImageSource) => {
    const canvas = document.createElement('canvas')
    canvas.width = 72
    canvas.height = 36
    const ctx = canvas.getContext('2d', { willReadFrequently: true })!
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, 72, 36)
    ctx.drawImage(img, 0, 0, 72, 36)
    const pixels = ctx.getImageData(0, 0, 72, 36).data
    return Array.from({ length: 72 * 36 }, (_, i) => (pixels[i * 4] * 3 + pixels[i * 4 + 1] * 6 + pixels[i * 4 + 2]) / 10)
  }
  const bitmap = await createImageBitmap(file)
  try {
    if (bitmap.width < 72 || bitmap.height < 36) return
    const values = normalized(bitmap)
    const mean = values.reduce((a, b) => a + b, 0) / values.length
    if (values.reduce((s, v) => s + (v - mean) ** 2, 0) / values.length < 100) return
    const scores = await Promise.all(candidates.map(async c => {
      const image = new Image()
      image.src = c.src
      await image.decode()
      const sample = normalized(image)
      const distance = values.map((v, i) => Math.abs(v - sample[i]))
      // 关注局部明显差异，防止同底色遮挡了关键图案的差别。
      const score = distance.reduce((s, d) => s + d * d, 0) / distance.length
      return { score, variant: c.variant, mismatch: distance.filter(d => d > 42).length }
    }))
    scores.sort((a, b) => a.score - b.score)
    const best = scores[0]
    if (best && best.score < 60 && best.mismatch < 7 && (!scores[1] || scores[1].score > best.score * 2 + 4)) return best.variant
  } finally { bitmap.close() }
}
