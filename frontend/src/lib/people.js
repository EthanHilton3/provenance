/** The user's people (who gave what), with their counts, shared by Items' Person grouping and the merge picker. */
import { reactive } from 'vue'
import { api } from './backend'

export const people = reactive({ list: [], loaded: false, error: '' })
let loading = null

export function loadPeople({ fresh = false } = {}) {
  if (people.loaded && !fresh) return Promise.resolve(people)
  loading ??= api.listPeople()
    .then((rows) => { people.list = rows; people.loaded = true; people.error = '' })
    .catch((e) => { people.error = e.message })
    .finally(() => { loading = null })
  return loading
}

export function forgetPeople() {
  people.loaded = false
}
