/**
 * Category field rules that don't need a screen. A template field is `{key, label, type, options?, scope?, show_if?}`
 * (supabase/category_tree.json describes the format):
 *   scope    "product" for facts about the product (edition, format, ISBN). Recorded only for now; S11/S12 show a
 *            linked release's values read-only.
 *   show_if  {key, equals}: the field applies only while that other field has that value (Albums: format = Vinyl).
 *
 * A hidden field keeps its value while you edit, so Vinyl → CD → Vinyl loses nothing. cleanForSave() removes it on
 * save. Keys the template doesn't know (an old category's fields) are never removed: they show as "other details",
 * except intake's "<key>_as_written" note once that pick-list has a value.
 */

const blank = (v) => v === undefined || v === null || (typeof v === 'string' && v.trim() === '')

/** Whether `field` applies, given the current values. A field that depends on a hidden field is hidden too. */
export function isVisible(field, values = {}, fields = [], seen = new Set()) {
  const cond = field.show_if
  if (!cond) return true
  if (seen.has(field.key)) return false // a loop in the template: treat as hidden rather than recurse forever
  const value = values[cond.key]
  if (blank(value) || String(value).trim() !== String(cond.equals)) return false
  const parent = fields.find((f) => f.key === cond.key)
  return !parent || isVisible(parent, values, fields, new Set([...seen, field.key]))
}

/** The template fields that apply to these values, in template order. */
export function visibleFields(fields = [], values = {}) {
  return fields.filter((f) => isVisible(f, values, fields))
}

/**
 * The attributes to save: values of template fields that are currently hidden are removed, and so is what the AI wrote
 * for a pick-list that now has a value. Everything else stays.
 */
export function cleanForSave(fields = [], attributes = {}) {
  const out = { ...attributes }
  for (const f of fields) {
    if (f.key in out && !isVisible(f, attributes, fields)) delete out[f.key]
    if (f.type === 'choice' && !blank(out[f.key])) delete out[`${f.key}_as_written`]
  }
  return out
}

/** An old category's field has no label here, so its key is made readable: piece_count -> Piece count. */
export function labelOf(key) {
  const words = String(key).replace(/_/g, ' ').trim()
  return words.charAt(0).toUpperCase() + words.slice(1)
}

const shownValue = (f, v) => (typeof v === 'boolean' ? (v ? 'Yes' : 'No') : String(v))

/**
 * An item's category fields as read-only rows `{key, label, value}`: each field shown now (show_if) that has a value,
 * in the category's order, then any value the category doesn't know (an old category's), never dropped. CategoryFields
 * and the item page's details (U3) both read them from here.
 */
export function attributeRows(fields = [], values = {}) {
  const rows = []
  for (const f of visibleFields(fields, values)) {
    const v = values?.[f.key]
    if (v === undefined || v === null || v === '') continue
    rows.push({ key: f.key, label: f.label, value: shownValue(f, v) })
  }
  const known = new Set(fields.map((f) => f.key))
  for (const [k, v] of Object.entries(values || {})) {
    if (known.has(k) || v === '' || v === null || v === undefined) continue
    rows.push({ key: k, label: labelOf(k), value: shownValue({}, v) })
  }
  return rows
}
