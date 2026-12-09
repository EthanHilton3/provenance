// Decode retail barcodes from raw grey images with zxing-wasm (the decoder the app's scanner uses).
// Usage: node decode.mjs <path to node_modules/zxing-wasm> <dir of .gray files>
// File name: <anything>__<w>x<h>.gray  (8-bit grey, row by row). Prints one JSON object per file on stdout:
//   {"file": "...", "hits": [{"text": "...", "format": "EAN-13"}]}
import { readFileSync, readdirSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { join } from 'node:path'

const [, , zxingDir, rawDir] = process.argv
if (!zxingDir || !rawDir) {
  console.error('usage: node decode.mjs <zxing-wasm dir> <gray dir>')
  process.exit(2)
}
const reader = await import(pathToFileURL(join(zxingDir, 'dist/es/reader/index.js')).href)
const wasmBinary = readFileSync(join(zxingDir, 'dist/reader/zxing_reader.wasm'))
await reader.prepareZXingModule({ overrides: { wasmBinary }, fireImmediately: true })

const FORMATS = ['EAN-13', 'UPC-A', 'EAN-8', 'UPC-E']
for (const name of readdirSync(rawDir).filter((n) => n.endsWith('.gray')).sort()) {
  const m = name.match(/__(\d+)x(\d+)\.gray$/)
  if (!m) continue
  const [w, h] = [Number(m[1]), Number(m[2])]
  const grey = readFileSync(join(rawDir, name))
  const rgba = new Uint8ClampedArray(w * h * 4)
  for (let i = 0; i < w * h; i++) rgba.fill(grey[i], i * 4, i * 4 + 3), (rgba[i * 4 + 3] = 255)
  let hits = []
  try {
    const res = await reader.readBarcodes({ data: rgba, width: w, height: h }, {
      formats: FORMATS, tryHarder: true, tryRotate: true, tryInvert: true, tryDownscale: true, maxNumberOfSymbols: 4,
    })
    hits = res.filter((r) => r.isValid !== false).map((r) => ({ text: r.text, format: r.format }))
  } catch (e) {
    hits = [{ error: String(e) }]
  }
  console.log(JSON.stringify({ file: name, hits }))
}
