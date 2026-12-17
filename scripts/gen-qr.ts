import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const ROOT_DIR = path.resolve(__dirname, '..')
const SEEDS_DIR = path.join(ROOT_DIR, 'scripts', 'seeds')
const PYTHON_BIN = path.join(ROOT_DIR, 'backend', '.venv', 'Scripts', 'python.exe')

interface CliArgs {
  modelId: string
  baseUrl: string
  batches: string[]
  outDir: string
  size: '50x30' | '60x40'
  lang?: 'zh' | 'en' | 'de'
}

interface SeedBundle {
  merchant: {
    id: string
    name: string
    cross_border_mode?: boolean
  }
  models: Array<{
    id: string
    code: string
    config_json: {
      region_profile?: string
      channel_compliance_profile?: string
      sticker_config?: {
        anti_mix_tag?: string
        title?: Record<string, string>
      }
      batches?: Array<{
        batch_code?: string
      }>
    }
  }>
}

function parseCli(argv: string[]): CliArgs {
  let modelId = ''
  let baseUrl = ''
  let batches: string[] = []
  let outDir = path.join(ROOT_DIR, 'output', 'qr')
  let size: '50x30' | '60x40' = '50x30'
  let lang: 'zh' | 'en' | 'de' | undefined

  const positional: string[] = []
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    if (arg === '--modelId' && argv[i + 1]) {
      modelId = argv[++i]
    } else if (arg === '--baseUrl' && argv[i + 1]) {
      baseUrl = argv[++i]
    } else if (arg === '--batches' && argv[i + 1]) {
      batches = argv[++i]
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
    } else if (arg === '--outDir' && argv[i + 1]) {
      outDir = path.resolve(process.cwd(), argv[++i])
    } else if (arg === '--size' && argv[i + 1]) {
      const s = argv[++i]
      if (s === '60x40' || s === '50x30') size = s
    } else if (arg === '--lang' && argv[i + 1]) {
      const l = argv[++i]
      if (l === 'zh' || l === 'en' || l === 'de') lang = l
    } else if (!arg.startsWith('--')) {
      positional.push(arg)
    }
  }

  if (!modelId && positional[0]) modelId = positional[0]
  if (!baseUrl && positional[1]) baseUrl = positional[1]

  if (!modelId || !baseUrl) {
    console.error(
      'Usage: node scripts/gen-qr.ts --modelId <modelId> --baseUrl <baseUrl> [--batches B1,B2] [--outDir ./output/qr] [--size 50x30|60x40]',
    )
    process.exit(1)
  }

  return { modelId: modelId.trim(), baseUrl: baseUrl.trim().replace(/\/+$/, ''), batches, outDir, size, lang }
}

function loadModelMetadata(modelId: string): {
  modelCode: string
  crossBorder: boolean
  compliance: string
  stickerConfig: Record<string, any>
  batches: string[]
} {
  if (fs.existsSync(SEEDS_DIR)) {
    for (const file of fs.readdirSync(SEEDS_DIR)) {
      if (!file.endsWith('.json')) continue
      const parsed = JSON.parse(fs.readFileSync(path.join(SEEDS_DIR, file), 'utf-8')) as SeedBundle
      const found = (parsed.models || []).find(
        (m) => m.id === modelId || m.code.toLowerCase() === modelId.toLowerCase(),
      )
      if (found) {
        const cfg = found.config_json || {}
        const crossBorder = Boolean(parsed.merchant?.cross_border_mode)
        const compliance = crossBorder
          ? 'AMAZON_PURE_SUPPORT'
          : cfg.channel_compliance_profile || 'STANDARD_DIRECT'
        const seedBatches = (cfg.batches || [])
          .map((b) => String(b.batch_code || '').trim())
          .filter(Boolean)
        return {
          modelCode: found.code || modelId,
          crossBorder,
          compliance,
          stickerConfig: cfg.sticker_config || {},
          batches: seedBatches.length ? seedBatches : ['STD'],
        }
      }
    }
  }

  return {
    modelCode: modelId.toUpperCase(),
    crossBorder: false,
    compliance: 'STANDARD_DIRECT',
    stickerConfig: {},
    batches: ['STD'],
  }
}

function escapeXml(str: string): string {
  return str
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&apos;')
}

function wrapByDisplayWidth(text: string, maxUnits: number, maxLines: number): string[] {
  const lines: string[] = []
  let cur = ''
  let curUnits = 0
  for (const ch of text.trim()) {
    const w = ch.charCodeAt(0) > 127 ? 2 : 1
    if (curUnits + w > maxUnits && cur) {
      lines.push(cur)
      cur = ch
      curUnits = w
      if (lines.length === maxLines) return lines
    } else {
      cur += ch
      curUnits += w
    }
  }
  if (cur && lines.length < maxLines) lines.push(cur)
  return lines
}

function generateQrMatrix(scanUrl: string): number[][] {
  const pyCode = [
    'import json, sys, qrcode',
    'qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_Q, box_size=1, border=1)',
    'qr.add_data(sys.argv[1])',
    'qr.make(fit=True)',
    'print(json.dumps([[1 if c else 0 for c in row] for row in qr.get_matrix()]))',
  ].join('\n')

  const pythonExec = fs.existsSync(PYTHON_BIN) ? PYTHON_BIN : 'python'
  const stdout = execFileSync(pythonExec, ['-c', pyCode, scanUrl], { encoding: 'utf-8' })
  return JSON.parse(stdout.trim()) as number[][]
}

function renderStickerSvg(opts: {
  scanUrl: string
  modelCode: string
  batchCode: string
  compliance: string
  stickerConfig: Record<string, any>
  size: '50x30' | '60x40'
  lang: 'zh' | 'en' | 'de'
}): string {
  const matrix = generateQrMatrix(opts.scanUrl)
  const modules = matrix.length
  const rects = matrix
    .flatMap((row, rIdx) =>
      row.map((cell, cIdx) => (cell ? `<rect x="${cIdx}" y="${rIdx}" width="1" height="1" fill="#0F172A"/>` : '')),
    )
    .join('')

  const titleMap = (opts.stickerConfig.title || {}) as Record<string, string>
  let hookTitle = titleMap[opts.lang] || titleMap.en || titleMap.zh || 'Setup Help / Parts Support'
  if (
    opts.compliance === 'AMAZON_PURE_SUPPORT' &&
    /(好评|五星|返现|红包|礼品卡|coupon|cashback|gift\s*card|5[\s-]*star|review|free\s*gift)/i.test(hookTitle)
  ) {
    hookTitle = 'Setup Help / Error Fix / Replacement Parts'
  }

  const wMm = opts.size === '60x40' ? 60 : 50
  const hMm = opts.size === '60x40' ? 40 : 30
  const vw = wMm * 10
  const vh = hMm * 10
  const qrBox = vh - 104
  const qrScale = qrBox / modules
  const textX = 22 + qrBox + 16

  const headlineLines = wrapByDisplayWidth(hookTitle, wMm === 50 ? 20 : 22, 3)
  const headlineFont = wMm === 50 ? 20 : 25
  const lineStep = wMm === 50 ? 28 : 34
  const headlineSvg = headlineLines
    .map(
      (line, i) =>
        `<text x="${textX}" y="${54 + i * lineStep}" font-family="Microsoft YaHei, Arial, sans-serif" ` +
        `font-size="${headlineFont}" font-weight="bold" fill="${i === 0 ? '#0F172A' : '#1D4ED8'}">${escapeXml(line)}</text>`,
    )
    .join('')

  const subRaw =
    opts.lang === 'zh' ? '贴于控制面板旁永久平面(禁贴撕膜)' : 'Stick on permanent flat panel'
  const subLines = wrapByDisplayWidth(subRaw, wMm === 50 ? 26 : 30, 2)
  const subFont = wMm === 50 ? 14 : 17
  const subBaseY = subLines.length > 1 ? vh - 114 : vh - 96
  const subSvg = subLines
    .map(
      (line, i) =>
        `<text x="${textX}" y="${subBaseY + i * (subFont + 6)}" font-family="Microsoft YaHei, Arial, sans-serif" ` +
        `font-size="${subFont}" fill="#475569">${escapeXml(line)}</text>`,
    )
    .join('')

  const footerTag = `${opts.modelCode} · BATCH ${opts.batchCode}`

  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${wMm}mm" height="${hMm}mm" viewBox="0 0 ${vw} ${vh}">
  <rect x="4" y="4" width="${vw - 8}" height="${vh - 8}" rx="20" ry="20" fill="#FFFFFF" stroke="#0F172A" stroke-width="4"/>
  <g transform="translate(20, 20) scale(${qrScale.toFixed(4)})">
    ${rects}
  </g>
  ${headlineSvg}
  ${subSvg}
  <rect x="4" y="${vh - 64}" width="${vw - 8}" height="60" rx="12" fill="#0F172A"/>
  <text x="${vw / 2}" y="${vh - 25}" text-anchor="middle" font-family="Microsoft YaHei, Arial, sans-serif" font-size="${wMm === 50 ? 22 : 26}" font-weight="bold" fill="#FFFFFF">${escapeXml(footerTag)}</text>
</svg>`
}

function main() {
  const args = parseCli(process.argv.slice(2))
  const meta = loadModelMetadata(args.modelId)
  const targetBatches = args.batches.length ? args.batches : meta.batches
  const effectiveLang: 'zh' | 'en' | 'de' = args.lang || (meta.crossBorder ? 'en' : 'zh')

  const modelOutDir = path.join(args.outDir, args.modelId)
  fs.mkdirSync(modelOutDir, { recursive: true })

  const manifest: Array<{ batch: string; scanUrl: string; file: string }> = []
  for (const batchCode of targetBatches) {
    const scanUrl = `${args.baseUrl}/s/${encodeURIComponent(args.modelId)}?batch=${encodeURIComponent(batchCode)}`
    const svg = renderStickerSvg({
      scanUrl,
      modelCode: meta.modelCode,
      batchCode,
      compliance: meta.compliance,
      stickerConfig: meta.stickerConfig,
      size: args.size,
      lang: effectiveLang,
    })

    const safeBatch = batchCode.replace(/[^a-zA-Z0-9_-]/g, '_')
    const fileName = `sticker_${args.modelId}_${safeBatch}_${args.size}.svg`
    const filePath = path.join(modelOutDir, fileName)
    fs.writeFileSync(filePath, svg, 'utf-8')
    manifest.push({ batch: batchCode, scanUrl, file: filePath })
    console.log(`[QR SVG] batch=${batchCode} url=${scanUrl} -> ${filePath}`)
  }

  const manifestPath = path.join(modelOutDir, 'manifest.json')
  fs.writeFileSync(manifestPath, JSON.stringify({ modelId: args.modelId, items: manifest }, null, 2), 'utf-8')
  console.log(`[DONE] Generated ${manifest.length} sticker SVG(s) in ${modelOutDir}`)
}

main()
