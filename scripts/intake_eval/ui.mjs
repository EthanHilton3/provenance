// What the confirmation card does between the API calls, using the frontend's own modules, so the harness saves
// exactly what the UI would save for an untouched card (components/IntakeCard.vue and CatalogMatch.vue).
// Reads one JSON request on stdin, writes one JSON reply on stdout.
import { catalogKind, catalogQuery, needsChoice, releaseBody, searchable, shareable } from '../../frontend/src/lib/catalog.js'
import { cleanForSave } from '../../frontend/src/lib/fields.js'
import { cardToDraft, confirmItem, followUps } from '../../frontend/src/lib/intake.js'

let text = ''
for await (const chunk of process.stdin) text += chunk
const req = JSON.parse(text)

const ops = {
  // IntakeCard onMounted, then CatalogMatch onMounted.
  plan({ card, fields, categories, job }) {
    const byId = Object.fromEntries(categories.map((c) => [c.id, c]))
    const { draft, flags, question } = cardToDraft(card, fields, { occasionId: job.occasion_id || '' })
    if (job.barcode) draft.attributes = { ...draft.attributes, barcode: job.barcode }
    const kind = catalogKind(draft.category_id, byId, card)
    const query = catalogQuery({ card, draft, kind, barcode: job.barcode })
    return {
      draft, flags, question, questions: followUps(draft, fields), kind, query,
      shareable: shareable(kind), search: shareable(kind) && searchable(kind) && Boolean(query.title || query.isbn),
    }
  },
  // IntakeCard save(): what is posted to /releases.
  release({ draft, choice, query, kind, barcode, declined, result }) {
    return {
      needsChoice: needsChoice({ share: true, kind, choice, result }),
      body: releaseBody(draft, { choice, query: { title: query.title, year: query.year }, kind, barcode, declined }),
    }
  },
  // IntakeCard saveItem(): cleanDraft() then confirmItem().
  item({ draft, releaseId, fields }) {
    const d = { ...draft, release_id: releaseId }
    return { item: confirmItem({ ...d, attributes: cleanForSave(fields, d.attributes) }) }
  },
}

process.stdout.write(JSON.stringify(ops[req.op](req)))
