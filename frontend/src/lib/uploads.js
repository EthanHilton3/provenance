/**
 * A queue of photos to upload to one item, one at a time, with progress and a per-photo error you can retry.
 * Add uses it before the item exists (files wait until `run(itemId)`); Detail runs it straight away.
 * Intake runs it with no item (`run(null)`): the photos are stored unattached and handed to intake jobs.
 */
import { reactive } from 'vue'
import { api } from './backend'

let seq = 0

export function useUploads() {
  const state = reactive({ list: [] })

  /** Adds files to the queue; `extra` fields go on each entry (intake's `stack`, a function of the index). */
  function add(files, extra = null) {
    files.forEach((file, i) => {
      state.list.push({
        key: ++seq,
        file,
        name: file.name,
        // Chrome and Firefox can't show HEIC; the row falls back to the file name. The server converts it anyway.
        preview: /^image\/(jpeg|png|webp|gif)$/.test(file.type) ? URL.createObjectURL(file) : null,
        status: 'waiting', // waiting | uploading | processing | done | error
        progress: 0,
        error: '',
        ...(typeof extra === 'function' ? extra(i) : typeof extra === 'object' ? extra : {}),
      })
    })
  }

  function remove(entry) {
    if (entry.preview) URL.revokeObjectURL(entry.preview)
    state.list = state.list.filter((e) => e !== entry)
  }

  /** Uploads everything not yet done. Resolves with the number that failed (0 = all good). */
  async function run(itemId, onDone) {
    for (const entry of state.list) {
      if (entry.status === 'done') continue
      entry.status = 'uploading'
      entry.progress = 0
      entry.error = ''
      try {
        const progress = (f) => {
          entry.progress = f
          // Once the bytes are up, the server still resizes and cleans the photo.
          if (f >= 1) entry.status = 'processing'
        }
        // V4a: an entry's Cut out switch (the add form's); without one the server decides (on for an item's first photo).
        const photo = itemId
          ? await api.uploadPhoto(itemId, entry.file, progress, typeof entry.cutout === 'boolean' ? { cutout: entry.cutout } : {})
          : await api.uploadIntakePhoto(entry.file, progress)
        entry.photo = photo
        entry.status = 'done'
        entry.progress = 1
        onDone?.(photo, entry)
      } catch (e) {
        entry.status = 'error'
        entry.error = e.message
      }
    }
    return state.list.filter((e) => e.status === 'error').length
  }

  function clearDone() {
    removeWhere((e) => e.status === 'done')
  }

  function removeWhere(pred) {
    for (const e of state.list) if (pred(e) && e.preview) URL.revokeObjectURL(e.preview)
    state.list = state.list.filter((e) => !pred(e))
  }

  const busy = () => state.list.some((e) => e.status === 'uploading' || e.status === 'processing')

  return { state, add, remove, removeWhere, run, clearDone, busy }
}
