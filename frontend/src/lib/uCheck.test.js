// Ethan's check of batch U (2026-12-09): the /code-review high findings on its fixes, each with a test.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { rereadLeftOut, rereadWent } from './stacks.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const card = read('components', 'IntakeCard.vue')

test('review 2: while a card is sent to be read again, Add photos, Make main and Remove wait', () => {
  // A photo added then would land after the card closed: on no item, in no job, listed nowhere.
  assert.match(card, /cardLocked\(\{ busy: busy\.value, adding: adding\.value \|\| !!rereading\.value \}\)/)
  assert.match(card, /accept="image\/\*" multiple :disabled="locked \|\| !!already" @change="addPhoto"/)
  assert.match(card, /:disabled="locked" @click="mainId = shown\.id">Make main/)
  assert.match(card, /:disabled="locked" @click="removeAdded\(shown\)">Remove/)
  assert.match(card, /if \(!files\.length \|\| locked\.value\) return/)
})

test('review 3: a read again whose reply was lost, but which went through, is treated as sent', () => {
  const ids = ['n1', 'n2']
  assert.equal(rereadWent({ status: 'queued', photo_ids: ['p1', 'n1', 'n2'] }, ids), true)
  assert.equal(rereadWent({ status: 'processing', photos: [{ id: 'p1' }, { id: 'n1' }, { id: 'n2' }] }, ids), true)
  assert.equal(rereadWent({ status: 'needs_review', photo_ids: ['p1', 'n1', 'n2'] }, ids), false) // the read is over or never was
  assert.equal(rereadWent({ status: 'queued', photo_ids: ['p1', 'n1'] }, ids), false)              // not with these photos
  assert.equal(rereadWent(null, ids), false)
  assert.equal(rereadWent({ status: 'queued', photo_ids: ['p1'] }, []), false)
  // On a failure the card asks how the job is, and when it went it keeps only the photos and goes on as on success;
  // otherwise it deletes the uploaded photos and says so.
  const failure = card.slice(card.indexOf('} catch (err) {\n    // The reply can be lost'), card.indexOf("rereadError.value = `Could not read it again."))
  assert.match(failure, /const now = ids\.length \? await api\.getIntakeJob\(props\.job\.id\)\.catch\(\(\) => null\) : null/)
  assert.match(failure, /if \(rereadWent\(now, ids\)\) \{\s*keep\(\)\s*emit\('reread', now, leftOut\)\s*return\s*\}/)
  assert.ok(failure.indexOf('rereadWent') < failure.indexOf('dropAddedPhotos'), 'photos in the job are never deleted first')
})

test('review 4: photos past the 4 are named, on the page that shows the card being read', () => {
  assert.equal(rereadLeftOut(2, 2), '')
  assert.equal(rereadLeftOut(3, 2), 'One photo was left out: a card is read from at most 4.')
  assert.equal(rereadLeftOut(5, 1), '4 photos were left out: a card is read from at most 4.')
  assert.match(card, /emit\('reread', job, leftOut\)/)
  assert.match(read('views', 'ReviewView.vue'), /function onReread\(j, said = ''\) \{\s*note\.value = said/)
})
