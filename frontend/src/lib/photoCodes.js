/**
 * Barcodes read off photos on the device, before upload (P2). Each photo picked or taken in the Add items sheet goes
 * through the scan page's own decoder (lib/scanner.js decodePhoto(): the browser's BarcodeDetector or the zxing-cpp
 * ponyfill, then pickCode()'s check digit), with no network and no AI. A stack's code is the first one read off its
 * photos, in order (lib/stacks.js stackCode()); the worker then looks it up before the model reads the photos.
 *
 * One photo at a time, so a dozen 12 MP photos never decode at once on a phone: a photo slower than READ_TIMEOUT_MS
 * reads as "no code" for now, but the next one still waits for it (up to HARD_WAIT_MS), and if it reads after all its
 * code is kept. A photo that can't be opened here (HEIC outside Safari) or a decoder that won't load reads as no code:
 * the photo is then sent exactly as before. Upload waits for the reading at most BATCH_WAIT_MS in all.
 */
export const READ_TIMEOUT_MS = 15000
export const HARD_WAIT_MS = 60000
export const BATCH_WAIT_MS = 20000

const LATE = Symbol('late')

function within(promise, ms) {
  if (!Number.isFinite(ms)) return promise
  let timer
  return Promise.race([promise, new Promise((resolve) => { timer = setTimeout(() => resolve(LATE), Math.max(0, ms)) })])
    .finally(() => clearTimeout(timer))
}

/**
 * `decode(file)` -> {code, kind} | null. `store` (entry key -> 'reading' | {code, kind} | null) is written as each
 * photo is read; pass a reactive object to show it. `settled(maxMs)` resolves true once every photo asked for so far
 * is read, or false after `maxMs` (the rest stay 'reading' and count as no code).
 */
export function codeReader(decode, store = {}, { timeoutMs = READ_TIMEOUT_MS, hardMs = HARD_WAIT_MS } = {}) {
  let chain = Promise.resolve()

  function read(key, file) {
    store[key] = 'reading'
    chain = chain.then(async () => {
      const running = Promise.resolve()
        .then(() => decode(file))
        .then((hit) => (hit && hit.code ? { code: hit.code, kind: hit.kind } : null), () => null)
      const first = await within(running, timeoutMs)
      if (first !== LATE) {
        store[key] = first
        return
      }
      store[key] = null // too slow: no code for now, but never a second decode beside this one
      const late = await within(running, hardMs - timeoutMs)
      if (late && late !== LATE) store[key] = late
    })
    return chain
  }

  const settled = (maxMs = Infinity) => within(chain.then(() => true), maxMs).then((r) => r === true)

  return { store, read, settled }
}
