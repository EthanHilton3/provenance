/** The user's occasions, loaded once per session and shared by every picker. */
import { reactive } from 'vue'
import { api } from './backend'

/**
 * The kinds a new occasion can be (the database's occasions_kind_check). CK2 added graduation and shower; a wedding, a
 * shower and a graduation start with "Thank-yous for this occasion" on, every other kind off.
 */
export const OCCASION_KINDS = [
  { value: 'other', label: 'Other' },
  { value: 'birthday', label: 'Birthday' },
  { value: 'holiday', label: 'Holiday' },
  { value: 'wedding', label: 'Wedding' },
  { value: 'shower', label: 'Shower' },
  { value: 'graduation', label: 'Graduation' },
  { value: 'trip', label: 'Trip' },
  { value: 'sale', label: 'Sale' },
  { value: 'purchase', label: 'Purchase' },
  { value: 'inherited', label: 'Inherited' },
]

export const occasions = reactive({ list: [], loaded: false, error: '' })
let loading = null

/** `fresh`: ask again even if loaded (Items does, since a rename, merge or delete elsewhere changes the list). */
export function loadOccasions({ fresh = false } = {}) {
  if (occasions.loaded && !fresh) return Promise.resolve(occasions)
  loading ??= api.listOccasions()
    .then((rows) => { occasions.list = rows; occasions.loaded = true; occasions.error = '' })
    .catch((e) => { occasions.error = e.message })
    .finally(() => { loading = null })
  return loading
}

/** A just-created occasion goes to the top, where the newest usually is. */
export function remember(o) {
  occasions.list = [o, ...occasions.list.filter((x) => x.id !== o.id)]
}

export function occasionName(id) {
  return occasions.list.find((o) => o.id === id)?.name || ''
}

/** After a rename, merge or delete: the next load asks the server again. */
export function forgetOccasions() {
  occasions.loaded = false
}
