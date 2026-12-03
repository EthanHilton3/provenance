import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  MAX_STACK, canAddTo, cardPhotos, countText, photoChoice, readyStacks, stackLabel, stackTogether, stacksOf, unstack,
} from './stacks.js'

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
