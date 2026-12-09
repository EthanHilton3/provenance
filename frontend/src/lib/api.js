/**
 * The one way the app talks to the FastAPI backend. Every request carries the signed-in user's Supabase access
 * token as a Bearer token; the backend works out who you are from that token alone.
 *
 * `createApi` takes its token source and transport as arguments so it can be tested without a browser or Supabase
 * (see api.test.js). The app's instance is in backend.js.
 */

export class ApiError extends Error {
  constructor(status, message, body = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.body = body
    this.fields = fieldErrorsOf(body)
  }
}

/** A PATCH with a stale `version`: someone saved the item after you loaded it. `current` is the row as it is now. */
export class ConflictError extends ApiError {
  constructor(message, current, body) {
    super(409, message, body)
    this.name = 'ConflictError'
    this.current = current
  }
}

/**
 * The readable message in a FastAPI error body. The backend sends three shapes:
 * `{detail: "No such item"}`, `{detail: {message: "..."}}` and, for validation, `{detail: [{msg: "..."}]}`.
 */
export function messageOf(body, fallback) {
  const d = body && body.detail
  if (typeof d === 'string') return d
  if (d && typeof d === 'object' && !Array.isArray(d) && typeof d.message === 'string') return d.message
  if (Array.isArray(d) && d[0] && typeof d[0].msg === 'string') {
    const where = Array.isArray(d[0].loc) ? d[0].loc.filter((p) => p !== 'body').join('.') : ''
    const msg = d[0].msg.replace(/^Value error, /, '')
    return where ? `${where}: ${msg}` : msg
  }
  return fallback || 'Something went wrong. Try again.'
}

/**
 * Validation errors by field, for showing each next to its input: `{name: "...", "attributes.piece_count": "..."}`.
 * A category field's key comes after `attributes`; the first error for a field wins. Empty for any other error.
 */
export function fieldErrorsOf(body) {
  const out = {}
  const d = body && body.detail
  if (!Array.isArray(d)) return out
  for (const e of d) {
    if (!e || !Array.isArray(e.loc) || typeof e.msg !== 'string') continue
    const [, field, key] = e.loc
    if (typeof field !== 'string') continue
    const name = field === 'attributes' && typeof key === 'string' ? `attributes.${key}` : field
    // A category field's value is text, a number or yes/no, so a type error from any one branch of that union is
    // reworded; a length error says how long text may be.
    const wrongType = field === 'attributes' && key !== undefined && e.type !== 'string_too_long'
    out[name] ??= wrongType ? 'Use text, a number or yes/no here.' : e.msg.replace(/^Value error, /, '')
  }
  return out
}

function errorFor(status, body, statusText) {
  // With a message next to each field, the notice only points at them.
  const hasFields = status === 422 && Object.keys(fieldErrorsOf(body)).length > 0
  const message = hasFields ? 'Some details need fixing. See the messages next to the fields.' : messageOf(body, statusText)
  // Only the stale-version 409 carries `current`; a unique-constraint 409 from the database does not.
  if (status === 409 && body && body.detail && typeof body.detail === 'object' && body.detail.current) {
    return new ConflictError(message, body.detail.current, body)
  }
  return new ApiError(status, message, body)
}

const enc = encodeURIComponent

/**
 * @param {object} opts
 * @param {() => Promise<string|null>} opts.getToken  the current access token, or null when signed out
 * @param {typeof fetch} [opts.fetch]
 * @param {() => XMLHttpRequest} [opts.createXhr]     for uploads: fetch cannot report upload progress
 * @param {(err: ApiError) => void} [opts.onUnauthorized]  called on a 401 (expired or revoked session)
 */
export function createApi({ getToken, fetch: fetchFn = (...a) => globalThis.fetch(...a), createXhr, onUnauthorized } = {}) {
  async function authHeaders() {
    const token = await getToken()
    return token ? { Authorization: `Bearer ${token}` } : {}
  }

  function fail(err) {
    if (err.status === 401 && onUnauthorized) onUnauthorized(err)
    throw err
  }

  async function request(method, path, body) {
    const headers = await authHeaders()
    const init = { method, headers }
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json'
      init.body = JSON.stringify(body)
    }
    let resp
    try {
      resp = await fetchFn(`/api${path}`, init)
    } catch {
      throw new ApiError(0, 'Could not reach the server. Check your connection and try again.')
    }
    if (!resp.ok) {
      const errBody = await resp.json().catch(() => null)
      fail(errorFor(resp.status, errBody, resp.statusText))
    }
    return resp.status === 204 ? null : resp.json()
  }

  /** Multipart upload with progress. `onProgress(fraction)` gets 0..1 as the bytes go up. */
  async function upload(path, file, onProgress) {
    const headers = await authHeaders()
    const xhr = (createXhr || (() => new XMLHttpRequest()))()
    const form = new FormData()
    form.append('file', file, file.name)
    return new Promise((resolve, reject) => {
      xhr.open('POST', `/api${path}`)
      for (const [k, v] of Object.entries(headers)) xhr.setRequestHeader(k, v)
      if (xhr.upload && onProgress) {
        xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(e.loaded / e.total) }
      }
      xhr.onerror = () => reject(new ApiError(0, 'Upload failed: could not reach the server.'))
      xhr.onload = () => {
        let body = null
        try { body = xhr.responseText ? JSON.parse(xhr.responseText) : null } catch { /* not JSON */ }
        if (xhr.status >= 200 && xhr.status < 300) return resolve(body)
        try { fail(errorFor(xhr.status, body, xhr.statusText)) } catch (e) { reject(e) }
      }
      xhr.send(form)
    })
  }

  return {
    request,
    listCategories: () => request('GET', '/categories'),
    categoryFields: (id) => request('GET', `/categories/${enc(id)}/fields`),

    /** One page, newest first. Pass the previous page's `next` as `cursor` for the page after it. */
    async listItems({ limit = 50, cursor = null, categoryId = null } = {}) {
      const q = new URLSearchParams({ limit: String(limit) })
      if (categoryId) q.set('category_id', categoryId)
      if (cursor) {
        q.set('before_created_at', cursor.created_at)
        q.set('before_id', cursor.id)
      }
      const items = await request('GET', `/items?${q}`)
      const last = items[items.length - 1]
      // A full page may or may not have more after it; a short page certainly doesn't.
      const next = items.length === limit && last ? { created_at: last.created_at, id: last.id } : null
      return { items, next }
    },
    getItem: (id) => request('GET', `/items/${enc(id)}`),
    createItem: (item) => request('POST', '/items', item),
    /** Already own it? (AO): my items like each candidate, {matches: [[...] per candidate]}. Up to 100, in the body. */
    checkOwned: (candidates) => request('POST', '/items/owned', { candidates }),
    /** `changes` must include the `version` you loaded. A stale one throws ConflictError with the current row. */
    updateItem: (id, changes) => request('PATCH', `/items/${enc(id)}`, changes),
    deleteItem: (id) => request('DELETE', `/items/${enc(id)}`),

    listPhotos: (itemId) => request('GET', `/items/${enc(itemId)}/photos`),
    /** `cutout` (V4a): the photo's Cut out switch, true or false; left out, the server turns it on for an item's first photo only. */
    uploadPhoto: (itemId, file, onProgress, { cutout } = {}) =>
      upload(`/items/${enc(itemId)}/photos${typeof cutout === 'boolean' ? `?cutout=${cutout}` : ''}`, file, onProgress),
    deletePhoto: (photoId) => request('DELETE', `/photos/${enc(photoId)}`),
    /** U3: keeps a photo's turn (0, 90, 180 or 270, clockwise) for every view and the AI; the file is never rewritten. */
    turnPhoto: (photoId, turn) => request('PATCH', `/photos/${enc(photoId)}`, { turn }),
    /** V4a: a photo's Cut out switch. On queues it for the cutout worker (instant if its cutout was made before); off keeps the file. */
    setPhotoCutout: (photoId, wanted) => request('PATCH', `/photos/${enc(photoId)}`, { cutout_wanted: Boolean(wanted) }),
    /** V4b (Adjust): a photo's framing. `changes` is { cutout_framing?, taken_framing? }, each { zoom, x, y } or null (the default). */
    setPhotoFraming: (photoId, changes) => request('PATCH', `/photos/${enc(photoId)}`, changes),
    /** V4a: "Try again" on a cutout that failed. */
    retryCutout: (photoId) => request('POST', `/photos/${enc(photoId)}/cutout/retry`),
    /** U3: "Make main": the photo goes first among its item's photos, the rest keep their order. */
    makeMainPhoto: (photoId) => request('POST', `/photos/${enc(photoId)}/main`),
    /** For "Add photo" on a review card: deletes the photo only while it is on no item and in no job (409 otherwise). */
    deleteUnattachedPhoto: (photoId) => request('DELETE', `/photos/${enc(photoId)}/unattached`),
    /** A photo with no item yet, for intake. */
    uploadIntakePhoto: (file, onProgress) => upload('/photos', file, onProgress),
    /** Fresh signed URLs for some of my photos, in the order asked; a gone one (or another owner's) is left out. */
    signPhotos: (ids) => request('GET', `/photos?ids=${ids.map(enc).join(',')}`),

    listOccasions: () => request('GET', '/occasions'),
    createOccasion: (occasion) => request('POST', '/occasions', occasion),
    // An occasion's and a person's page (S14b): {occasion | person, things}; each thing has its version, giver and
    // occasion names, whether it needs a thank-you (`needs_thank_you`, CK2) and when one was sent, and a signed photo_url.
    getOccasion: (id) => request('GET', `/occasions/${enc(id)}`),
    renameOccasion: (id, name) => request('PATCH', `/occasions/${enc(id)}`, { name }),
    /** CK2: "Thank-yous for this occasion" on or off. The occasion as saved. */
    setOccasionThankYous: (id, on) => request('PATCH', `/occasions/${enc(id)}`, { thank_yous: on }),
    deleteOccasion: (id) => request('DELETE', `/occasions/${enc(id)}`),
    /** Everything from occasion `id` moves to `intoId`, and `id` goes. {moved, into}. */
    mergeOccasion: (id, intoId) => request('POST', `/occasions/${enc(id)}/merge`, { into: intoId }),
    /** Each person with `things` (every gift they are a giver of), `from_them`, `with_group` and `thanks_to_send`. */
    listPeople: () => request('GET', '/people'),
    createPerson: (person) => request('POST', '/people', person),
    getPerson: (id) => request('GET', `/people/${enc(id)}`),
    renamePerson: (id, name) => request('PATCH', `/people/${enc(id)}`, { name }),
    deletePerson: (id) => request('DELETE', `/people/${enc(id)}`),
    mergePerson: (id, intoId) => request('POST', `/people/${enc(id)}/merge`, { into: intoId }),
    /**
     * Thank-yous marked sent on `sentOn` (YYYY-MM-DD), or undone (`sent` false, no date), one or several in one call,
     * the ids in the body. G1: each is one giver's, so `rows` is [{item, person, version}] (the thing's version). All
     * are saved or none: a stale version on any is a 409 whose message names them. {rows: [{item, person, version,
     * sent, sent_on}]}.
     */
    markThankYous: (rows, sent, sentOn = null) => request('POST', '/thank-yous', sent ? { rows, sent, sent_on: sentOn } : { rows, sent }),
    // G1: groups of people who give together. Each listed with `members` ([{person, name}]), `people`, `things` and
    // `thanks_to_send`; a group's page is {group, things}; delete answers {things} (its gifts, kept).
    listGroups: () => request('GET', '/groups'),
    createGroup: (name, members) => request('POST', '/groups', { name, members }),
    getGroup: (id) => request('GET', `/groups/${enc(id)}`),
    renameGroup: (id, name) => request('PATCH', `/groups/${enc(id)}`, { name }),
    setGroupMembers: (id, members) => request('PATCH', `/groups/${enc(id)}`, { members }),
    deleteGroup: (id) => request('DELETE', `/groups/${enc(id)}`),

    /** `open: true` lists only jobs still waiting on the AI or on you. */
    listIntakeJobs: ({ open = false, limit = 50 } = {}) => request('GET', `/intake/jobs?${new URLSearchParams({ open: String(open), limit: String(limit) })}`),
    getIntakeJob: (id) => request('GET', `/intake/jobs/${enc(id)}`),
    /**
     * One job per stack: each a list of 1 to 4 photo ids of one item, in order (the first is the main one); a photo on
     * its own is a stack of one. `barcode`: one item whose barcode the catalog didn't know; the job keeps the code.
     * `stackBarcodes` (P2): the codes read off the photos, one per stack in the same order (null for none); the
     * worker looks each up before the AI reads the photos. Not with `barcode`.
     */
    createIntakeStacks: (stacks, mode, occasionId = null, barcode = null, stackBarcodes = null) =>
      request('POST', '/intake/jobs', {
        stacks, mode, ...(occasionId ? { occasion_id: occasionId } : {}), ...(barcode ? { barcode } : {}),
        ...(stackBarcodes?.some(Boolean) ? { stack_barcodes: stackBarcodes } : {}),
      }),
    /** The caller's daily counters (P2): {photos, barcode_lookups}, each {used, limit, next_at}. */
    limitsToday: () => request('GET', '/limits/today'),

    /** {status: found | not_found | unavailable, barcode, release, hints, message}. 422 for a code that isn't valid. */
    lookupBarcode: (code) => request('POST', '/barcodes/lookup', { code }),
    /** {status: ok | skipped | unavailable, step, strength: strong | weak, candidates, sources, message}. */
    /** `collection`: the AI's card says it is a box set, so TMDB's collections are searched too (F5). */
    searchCatalog: ({ title, kind, year = null, isbn = null, collection = false }) =>
      request('POST', '/catalog/search', { title, kind, ...(year ? { year } : {}), ...(isbn ? { isbn } : {}),
        ...(collection ? { collection: true } : {}) }),
    /** A shared release from approved catalog facts. {status: created | existing | similar | unavailable, release, similar}. */
    createRelease: (body) => request('POST', '/releases', body),
    /** The title a new shared work would take: {title}, null when no work would be made. */
    workTitle: (title, kind) => request('POST', '/releases/work-title', { title, kind }),
    /** Links a release that has no work yet: `pick` is {ref} or a set's {refs}. {linked, work, works}: a release that
     * has works keeps them. */
    linkReleaseWork: (releaseId, pick) => request('POST', `/releases/${enc(releaseId)}/work`,
      typeof pick === 'string' ? { ref: pick } : pick),
    /** A shared release and its works in order (a box set lists every film). */
    getRelease: (id) => request('GET', `/releases/${enc(id)}`),
    /** 409 if already saved (another tab, a double tap): the error body's detail.job lists what was saved. */
    /** `mainPhotoId`: the photo to show first on the item; `extraPhotoIds`: photos added on the card (the AI didn't read them);
     *  `cutoutPhotoIds` (V4a): the card's photos with Cut out on, queued once the item is saved. */
    confirmIntakeJob: (id, items, { mainPhotoId = null, extraPhotoIds = [], cutoutPhotoIds = [] } = {}) =>
      request('POST', `/intake/jobs/${enc(id)}/confirm`, {
        items, ...(mainPhotoId ? { main_photo_id: mainPhotoId } : {}), ...(extraPhotoIds.length ? { extra_photo_ids: extraPhotoIds } : {}),
        ...(cutoutPhotoIds.length ? { cutout_photo_ids: cutoutPhotoIds } : {}),
      }),
    // Collections (S14a). `scope: 'all'` lists every collection with its depth and counts, for the Inside and Move pickers.
    listCollections: ({ scope = 'top' } = {}) => request('GET', `/collections?scope=${enc(scope)}`),
    /** {collection, path, children, things, share}. */
    getCollection: (id) => request('GET', `/collections/${enc(id)}`),
    createCollection: ({ name, parentId = null, itemIds = [] }) =>
      request('POST', '/collections', { name, ...(parentId ? { parent_id: parentId } : {}), item_ids: itemIds }),
    renameCollection: (id, name) => request('PATCH', `/collections/${enc(id)}`, { name }),
    /** `parentId` null is the top level. A move too deep or into itself is a 422 in plain words. */
    moveCollection: (id, parentId) => request('PATCH', `/collections/${enc(id)}`, { parent_id: parentId }),
    deleteCollection: (id) => request('DELETE', `/collections/${enc(id)}`),
    addToCollection: (id, itemIds) => request('POST', `/collections/${enc(id)}/items`, { item_ids: itemIds }),
    removeFromCollection: (id, itemIds) => request('POST', `/collections/${enc(id)}/items/remove`, { item_ids: itemIds }),
    /** Up to four things from it or any collection inside it, in order; [] goes back to the newest four (CK1). */
    setCollectionCovers: (id, itemIds) => request('PUT', `/collections/${enc(id)}/covers`, { item_ids: itemIds }),
    /** Every thing in it and below, once each: {things: [{id, name, category_id, photo_url, cover_rank, places}]}. */
    collectionInside: (id) => request('GET', `/collections/${enc(id)}/inside`),
    /** An uploaded cover (CK3), in place of the chosen things while it is set: {cover_url}. */
    uploadCollectionCover: (id, file, onProgress) => upload(`/collections/${enc(id)}/cover-photo`, file, onProgress),
    /** Takes the uploaded cover off; the chosen things (or the newest four) show again. */
    removeCollectionCover: (id) => request('DELETE', `/collections/${enc(id)}/cover-photo`),
    shareCollection: (id) => request('POST', `/collections/${enc(id)}/share`),
    stopSharingCollection: (id) => request('DELETE', `/collections/${enc(id)}/share`),
    /** The public page: no sign-in. A wrong or cleared link is a 404 that says "This link doesn't work any more". */
    /** {root_id, collection, path, children, things, inside}; `id` opens a collection inside it (CK3). A collection
     * outside the link is the same 404. */
    getSharedCollection: (token, id = null) => request('GET', id ? `/shared/${enc(token)}/${enc(id)}` : `/shared/${enc(token)}`),

    // Sets (S15a). The sets on my tab, each {id, name, mine, total, have, need, done, added_at, mosaic}.
    listSets: () => request('GET', '/sets'),
    /** Ready-made checklists: {results: [{kind: set | collection, id, ref, name, pieces, on_tab, source}], status, message}. */
    findSets: (query) => request('POST', '/sets/find', { query }),
    /** A catalog set (`setId`) or a TMDB collection (`ref`) onto my tab: {set_id, added, created}. */
    addSet: ({ setId = null, ref = null }) => request('POST', '/sets/add', setId ? { set_id: setId } : { ref }),
    /** My own set: `pieces` [{name, item_id?}] in order. {id}. */
    createSet: ({ name, pieces }) => request('POST', '/sets', { name, pieces }),
    // A set's page (S15b). {set, pieces: [{position, name, state, filled, thing}], collections: [{id, name, path}]}.
    getSet: (id) => request('GET', `/sets/${enc(id)}`),
    renameSet: (id, name) => request('PATCH', `/sets/${enc(id)}`, { name }),
    /** My own set; its things are kept. */
    deleteSet: (id) => request('DELETE', `/sets/${enc(id)}`),
    /** A ready-made set off my tab (with the pieces I filled by hand). */
    removeSetFromMine: (id) => request('DELETE', `/sets/${enc(id)}/tab`),
    /** One of my things fills a piece by hand; `itemId` null empties it. */
    fillPiece: (setId, position, itemId) => request('PUT', `/sets/${enc(setId)}/pieces/${enc(position)}`, { item_id: itemId }),
    // The item page (S15b): In sets [{id, name, mine, total, have, need, done, cells: [{position, name, state}]}] and In collections [{id, name, path}].
    itemSets: (itemId) => request('GET', `/items/${enc(itemId)}/sets`),
    itemCollections: (itemId) => request('GET', `/items/${enc(itemId)}/collections`),

    discardIntakeJob: (id) => request('POST', `/intake/jobs/${enc(id)}/discard`),
    retryIntakeJob: (id) => request('POST', `/intake/jobs/${enc(id)}/retry`),
    /** "Add a photo and read again": the new photos (uploaded with uploadIntakePhoto) join the job; the AI reads it again. */
    rereadIntakeJob: (id, photoIds) => request('POST', `/intake/jobs/${enc(id)}/reread`, { photo_ids: photoIds }),
  }
}
