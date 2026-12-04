/**
 * Barcodes read off photos on the device, before upload (P2). Each photo picked or taken in Add from photos goes
 * through the scan page's own decoder (lib/scanner.js decodePhoto(): the browser's BarcodeDetector or the zxing-cpp
 * ponyfill, then pickCode()'s check digit), with no network and no AI. A stack's code is the first one read off its
 * photos, in order (lib/stacks.js stackCode()); the worker then looks it up before the model reads the photos.
 *
 * One photo at a time, so a dozen 12 MP photos never decode at once on a phone. A photo that can't be opened here
 * (HEIC outside Safari), a decoder that won't load, or one slower than the timeout reads as "no code": the photo is
 * then sent exactly as before.
 */
export const READ_TIMEOUT_MS = 15000

/**
 * `decode(file)` -> {code, kind} | null. `store` (entry key -> 'reading' | {code, kind} | null) is written as each
 * photo is read; pass a reactive object to show it. `settled()` resolves once every photo asked for so far is read.
 */
export function codeReader(decode, store = {}, { timeoutMs = READ_TIMEOUT_MS } = {}) {
  let chain = Promise.resolve()

  function read(key, file) {
    store[key] = 'reading'
    chain = chain.then(async () => {
      let hit = null
      let timer
      try {
        hit = await Promise.race([
          decode(file),
          new Promise((resolve) => { timer = setTimeout(() => resolve(null), timeoutMs) }),
        ])
      } catch {
        hit = null
      } finally {
        clearTimeout(timer)
      }
      store[key] = hit && hit.code ? { code: hit.code, kind: hit.kind } : null
    })
    return chain
  }

  return { store, read, settled: () => chain }
}
