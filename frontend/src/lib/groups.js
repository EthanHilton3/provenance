/** G1: the user's groups (people who give together), with who is in each, shared by the From picker and Items by Person. */
import { reactive } from 'vue'
import { api } from './backend'

export const groups = reactive({ list: [], loaded: false, error: '' })
let loading = null

export function loadGroups({ fresh = false } = {}) {
  if (groups.loaded && !fresh) return Promise.resolve(groups)
  loading ??= api.listGroups()
    .then((rows) => { groups.list = rows; groups.loaded = true; groups.error = '' })
    .catch((e) => { groups.error = e.message })
    .finally(() => { loading = null })
  return loading
}

export function forgetGroups() {
  groups.loaded = false
}
