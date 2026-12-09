import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  MAX_STACK, addedIds, canAddTo, canRemove, cardLocked, cardPhotos, countText, dropAddedPhotos, followMerge, photoChoice,
  placeInStack, readyStacks, stackLabel, stackTogether, stacksOf, unstack, MAX_ADDED, addPlan, addedSays, keepOnReread, keptMain, rereadHint, rereadOffer, restoreAdded,
} from './stacks.js'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const entry = (key, stack, extra = {}) => ({ key, stack, status: 'waiting', ...extra })

test('photos are their own items until stacked, and a stack keeps the order shot', () => {
  const list = [entry(1, 'a'), entry(2, 'b'), entry(3, 'c'), entry(4, 'd')]
  assert.deepEqual(stacksOf(list).map((g) => g.map((e) => e.key)), [[1], [2], [3], [4]])
  const { list: out } = stackTogether(list, ['b', 'd'])
  assert.deepEqual(stacksOf(out).map((g) => g.map((e) => e.key)), [[1], [2, 4], [3]])
  assert.deepEqual(out.filter((e) => e.stack === 'b').map((e) => e.key), [2, 4]) // the first chosen stack's id
})

test('a stack holds up to four photos, and two or more must be chosen', () => {
  const list = [1, 2, 3, 4, 5].map((n) => entry(n, `s${n}`))
  assert.match(stackTogether(list, ['s1', 's2', 's3', 's4', 's5']).error, /up to 4/)
  assert.match(stackTogether(list, ['s1']).error, /two or more/)
  const { list: four } = stackTogether(list, ['s1', 's2', 's3', 's4'])
  assert.equal(stacksOf(four)[0].length, MAX_STACK)
  assert.equal(canAddTo(four, 's1'), false)
  assert.equal(canAddTo(four, 's5'), true)
  // Stacking onto an existing stack still counts every photo.
  const { list: two } = stackTogether(list, ['s1', 's2'])
  assert.match(stackTogether(two, ['s1', 's3', 's4', 's5']).error, /up to 4/)
})

test('tapping a stack unstacks it, every photo back to its own item, in place', () => {
  const { list } = stackTogether([entry(1, 'a'), entry(2, 'b'), entry(3, 'c')], ['a', 'c'])
  const out = unstack(list, 'a')
  assert.deepEqual(out.map((e) => e.key), [1, 3, 2])
  assert.equal(new Set(out.map((e) => e.stack)).size, 3)
  assert.equal(out[0].stack, 'a')
})

test('only stacks whose every photo is uploaded and unsent go to the AI', () => {
  const done = (key, stack, id, extra = {}) => entry(key, stack, { status: 'done', photo: { id }, ...extra })
  const list = [done(1, 'a', 'p1'), done(2, 'a', 'p2'), done(3, 'b', 'p3'), entry(4, 'b', { status: 'error' }),
    done(5, 'c', 'p5', { queued: true }), done(6, 'd', 'p6')]
  assert.deepEqual(readyStacks(list), [['p1', 'p2'], ['p6']])
})

test('the button and the waiting list say how many items and photos', () => {
  assert.equal(countText([entry(1, 'a')]), '1 photo')
  assert.equal(countText([entry(1, 'a'), entry(2, 'b')]), '2 photos')
  assert.equal(countText([entry(1, 'a'), entry(2, 'a'), entry(3, 'a'), entry(4, 'b')]), '2 items (4 photos)')
  assert.equal(stackLabel({ mode: 'single', photos: [{}, {}, {}] }), '3 photos · 1 item')
  assert.equal(stackLabel({ mode: 'single', photos: [{}] }), '')
  assert.equal(stackLabel({ mode: 'group', photos: [{}, {}] }), '')
})

test('the review card shows the main photo first and confirm sends only what changed', () => {
  const job = [{ id: 'p1' }, { id: 'p2' }]
  const added = [{ id: 'x1' }]
  assert.deepEqual(cardPhotos(job, added, null).map((p) => [p.id, p.added]), [['p1', false], ['p2', false], ['x1', true]])
  assert.deepEqual(cardPhotos(job, added, 'x1').map((p) => p.id), ['x1', 'p1', 'p2'])
  assert.deepEqual(cardPhotos(job, added, 'gone').map((p) => p.id), ['p1', 'p2', 'x1'])
  assert.deepEqual(photoChoice(job, [], null), {})
  assert.deepEqual(photoChoice(job, [], 'p1'), {})
  assert.deepEqual(photoChoice(job, added, 'p2'), { mainPhotoId: 'p2', extraPhotoIds: ['x1'] })
  assert.deepEqual(photoChoice([], added, 'x1'), { mainPhotoId: 'x1', extraPhotoIds: ['x1'] })
})

test('a camera shot, Next item, a second shot, Same item, then + Another photo: the new shot joins the merged item', () => {
  // The same steps PhotoBatch takes: onFiles (camera) sets cameraStack; sameItem follows the merge; anotherShot places.
  let list = [entry('A', 'sA')]
  let camera = 'sA'
  camera = null                                   // Next item
  list = [...list, entry('D', 'sD')]
  camera = 'sD'                                   // the second camera shot starts its own item
  const chosen = ['sA', 'sD']
  const out = stackTogether(list, chosen)
  assert.equal(out.into, 'sA')                    // merged into the earlier stack, so 'sD' no longer exists
  list = out.list
  camera = followMerge(camera, chosen, out.into)
  assert.equal(camera, 'sA')
  assert.equal(canAddTo(list, camera), true)
  list = placeInStack(list, entry('spine', camera))
  assert.deepEqual(stacksOf(list).map((g) => g.map((e) => e.key)), [['A', 'D', 'spine']])
  // A stack that is gone gives null, never a stray item at the front.
  assert.equal(placeInStack(list, entry('x', 'sD')), null)
  assert.equal(followMerge('sB', chosen, 'sA'), 'sB')
  assert.equal(followMerge(null, chosen, 'sA'), null)
})

test('a tile with a failed photo can be removed, even with other photos of the stack uploaded', () => {
  assert.equal(canRemove([entry(1, 'a', { status: 'done' }), entry(2, 'a', { status: 'error' })]), true)
  assert.equal(canRemove([entry(1, 'a'), entry(2, 'a')]), true)
  assert.equal(canRemove([entry(1, 'a', { status: 'done' }), entry(2, 'a')]), false)
  assert.equal(canRemove([entry(1, 'a', { status: 'uploading' })]), false)
})

test('Save and Discard wait while a photo is being added to the card', () => {
  assert.equal(cardLocked({ busy: false, adding: true }), true)
  assert.equal(cardLocked({ busy: true, adding: false }), true)
  assert.equal(cardLocked({ busy: false, adding: false }), false)
})

test('discarding a card deletes the photos added on it, through the unattached-only delete', async () => {
  const calls = []
  const api = {
    deleteUnattachedPhoto: async (id) => {
      calls.push(id)
      if (id === 'saved') throw Object.assign(new Error('saved on an item'), { status: 409 })
    },
  }
  const kept = { kind: 'single', photos: { mainId: null, added: [{ id: 'x1' }, { id: 'saved' }] } }
  assert.deepEqual(addedIds(kept), ['x1', 'saved'])
  assert.deepEqual(await dropAddedPhotos(api, addedIds(kept)), ['x1']) // the one on an item is refused and kept
  assert.deepEqual(calls, ['x1', 'saved'])
  assert.deepEqual(addedIds(null), [])
  assert.deepEqual(addedIds({ kind: 'single' }), [])
})

// ---- Ethan's check of batch U (2026-12-09) ----

test('a card\'s added photos after a reload: signed again; gone or taken ones dropped; no answer keeps them blank', () => {
  const kept = [{ id: 'a' }, { id: 'b' }, { id: 'c' }, { id: 'd' }]
  const answer = [
    { id: 'c', url: 'https://x/c', item_id: null, intake_job_id: null },
    { id: 'a', url: 'https://x/a', item_id: null, intake_job_id: null },
    { id: 'd', url: 'https://x/d', item_id: 'item-1', intake_job_id: null }, // saved onto an item from another tab
  ] // 'b' is gone
  assert.deepEqual(restoreAdded(kept, answer), [{ id: 'a', url: 'https://x/a' }, { id: 'c', url: 'https://x/c' }])
  assert.deepEqual(restoreAdded(kept, null), kept.map((p) => ({ id: p.id, url: null })))
  assert.deepEqual(restoreAdded([], []), [])
  assert.deepEqual(restoreAdded([{ id: 'a' }], [{ id: 'a', url: null, item_id: null, intake_job_id: null }]), [{ id: 'a', url: null }])
})

test('the main photo after a reload: kept, unless it was an added photo that is gone', () => {
  assert.equal(keptMain(null, ['a'], []), null)
  assert.equal(keptMain('job-photo-2', ['a'], []), 'job-photo-2') // a photo the AI read is never dropped here
  assert.equal(keptMain('a', ['a', 'b'], [{ id: 'a' }]), 'a')
  assert.equal(keptMain('b', ['a', 'b'], [{ id: 'a' }]), null)
})

test('Add photos on a card takes several, up to 15 in all, and says what was left out', () => {
  assert.equal(MAX_ADDED, 15)
  assert.deepEqual(addPlan(5, 0), { take: 5, over: 0 })
  assert.deepEqual(addPlan(20, 0), { take: 15, over: 5 })
  assert.deepEqual(addPlan(3, 13), { take: 2, over: 1 })
  assert.deepEqual(addPlan(2, 15), { take: 0, over: 2 })
  assert.equal(addedSays({}), '')
  assert.equal(addedSays({ over: 1 }), 'One photo was left out: a card holds 15.')
  assert.equal(addedSays({ failed: 2, over: 3, lastError: 'Photo is over the 15 MB limit' }),
    '2 photos could not be added. Photo is over the 15 MB limit. 3 photos were left out: a card holds 15.')
})

test('the card\'s Add photos input takes several, and a reload signs added photos again', () => {
  const card = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '..', 'components', 'IntakeCard.vue'), 'utf8')
  assert.match(card, /<input class="sr-only" type="file" accept="image\/\*" multiple :disabled="locked \|\| !!already" @change="addPhoto" \/>/)
  assert.match(card, /await api\.signPhotos\(ids\)\.catch\(\(\) => null\)/)
  assert.match(card, /added\.value = restoreAdded\(kept\.photos\.added, answer\)/)
})

test('"Add a photo and read again": a single card waiting, with a question from the AI and room under 4 photos', () => {
  const base = { mode: 'single', status: 'needs_review', question: 'Which edition is it?', photos: 1 }
  assert.deepEqual(rereadOffer(base), { show: true, room: 3 })
  assert.deepEqual(rereadOffer({ ...base, photos: 3 }), { show: true, room: 1 })
  assert.equal(rereadOffer({ ...base, photos: 4 }).show, false)
  assert.equal(rereadOffer({ ...base, question: '' }).show, false)
  assert.equal(rereadOffer({ ...base, mode: 'group' }).show, false)
  assert.equal(rereadOffer({ ...base, status: 'failed' }).show, false)
  assert.equal(rereadOffer({ ...base, saved: true }).show, false)
  assert.match(rereadHint(3), /up to 4; 3 more fit/)
  assert.match(rereadHint(1), /one more fits/)
  assert.match(rereadHint(2), /Changes you made on this card are replaced; photos you added stay\./)
})

test('read again keeps the added photos, the main one and the barcode answer, and drops the old reading', () => {
  const kept = { kind: 'single', draft: { name: 'Old' }, flags: { name: true }, question: 'Which?', hitUsed: true, hitDeclined: true,
    photos: { mainId: 'a', added: [{ id: 'a' }] } }
  assert.deepEqual(keepOnReread(kept), { photos: { mainId: 'a', added: [{ id: 'a' }] }, hitDeclined: true })
  assert.deepEqual(keepOnReread(null), { photos: { mainId: null, added: [] }, hitDeclined: false })
  assert.equal(keepOnReread(kept).kind, undefined) // so the new card is built from the new reading
})

test('the card offers read again under a question from the AI; the page shows it being read', () => {
  const here = dirname(fileURLToPath(import.meta.url))
  const card = readFileSync(join(here, '..', 'components', 'IntakeCard.vue'), 'utf8')
  assert.match(card, /<FollowUps [^>]*>\s*<template v-if="reread\.show" #after-question>/)
  assert.match(card, /Add a photo and read again/)
  assert.match(card, /await api\.rereadIntakeJob\(props\.job\.id, ids\)/)
  assert.match(card, /await dropAddedPhotos\(api, ids\) \/\/ uploaded but not in the job/)
  assert.match(card, /adding: adding\.value \|\| !!rereading\.value/)
  const follow = readFileSync(join(here, '..', 'components', 'FollowUps.vue'), 'utf8')
  assert.match(follow, /<p v-if="aiQuestion" class="ai">[\s\S]*?<\/p>\s*<!--[^>]*-->\s*<slot v-if="aiQuestion" name="after-question" \/>/)
  const page = readFileSync(join(here, '..', 'views', 'ReviewView.vue'), 'utf8')
  assert.match(page, /<IntakeCard [^>]*@reread="onReread"/)
  assert.match(page, /function onReread\(j, said = ''\) \{\s*note\.value = said\s*\/\/[^\n]*\n\s*job\.value = j/)
})
