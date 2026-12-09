## V4 check fixes: grows that start at once, Back that shrinks, no sideways page (built, waits for Ethan's check)

Branch `v4-check-fixes`, from main at 700e81f. Test/fix session, from Claude's browser walk of V4a and V4b on Ethan's own
data (his running app, the cloud database, Chrome at 1920 px and a 390 px frame). Migration: none. Intake prompt: unchanged.

### What was found (the walk, before the fixes)

| # | Finding | Measured |
|---|---|---|
| 1 | Every grow froze the page before it moved: the item page drew its photo frame, and a collection its cover band, only after its data arrived, and the grow waits for that target | 0.85 to 1.25 s on a laptop; once 2 s in the phone frame, then skipped |
| 2 | The in-app "‹ Back" link never shrank: Back looked for its tile once, before the list had drawn (the browser's own Back sometimes worked, because putting the scroll back gave the list time) | skipped every time |
| 3 | The item page scrolled sideways on a phone with five or more photos: the add slot's hidden file input is absolute and nothing round it was positioned, so it escaped the thumbnail row's scroll box | page 454 px wide in 373 |
| 4 | The Nintendo tile said 18 things and its page 19 | **Not a bug:** Ethan was adding things while the walk ran; both read the same function and agree (29 and 29) |
| 5 | After Edit (and Adjust) closed, the frame showed "Photo 5 of 6" instead of 1 | Didn't happen again in two tries; guarded (below) |
| 6 | The item page's back link said "‹ Collection" when it came from Nintendo | |

### What was built

- **Grows that start at once (1):** a tap hands the tile's pictures to the page it opens (`lib/growHandoff.js`:
  `picturesOf`, `handOff`, `takeHandoff`, `standInCollection`), and the item page draws a **stand-in frame** (the 3b
  frame's size, radius and card, the picture contained in 84% by 88% over its tint, a cutout with its shadow) while it
  loads; a collection draws a **stand-in cover band** the same way. The grow finds its target in the first frames. The
  waits are short now (`FORWARD_WAIT_MS` 350, `BACK_WAIT_MS` 600; it was 1.2 s), and a page that isn't ready in time
  just changes. Measured after: a collection opened in 0.29 s the first time and 0.085 s after; an item in 0.065 s.
- **Back that shrinks (2):** both ways wait, briefly (`waitBudget`), and putting the scroll back never runs past the
  budget. Collections, a collection and Items draw what they showed last at once (`lib/pageCache.js`, in memory only,
  cleared on sign-out and when another account signs in), then ask again. Items keeps the pages loaded before under the
  fresh first page (`firstPageAgain`), so going back doesn't cut the list short. Measured after: the in-app Back from an
  item to Nintendo shrank (0.14 s), with the scroll put back and the tile on screen; Nintendo to Collections too (0.16 s).
- **No sideways page (3):** the thumbnail row and the add slot are positioned, so the hidden input stays inside; the row
  has no scrollbar (a swipe, the wheel and the frame's arrows and keys still move it). **Just added** keeps a scrollbar on a
  laptop (a plain mouse needs one) but a thin one in the theme's colours. Measured after: 375 px in 375.
- **The shown photo stays put (5):** when the slides change width (a sheet hiding the page's scrollbar, a turned phone),
  a ResizeObserver puts the scroll back on the shown photo, and a scroll caused by that isn't read as a swipe.
- **"‹ Nintendo" (6):** the back link names a collection this visit has seen (`knownName` in `lib/backRow.js`).

### Decided here (tell me if you want it the other way)

- **The stand-in shows what the tile showed** (the cutout if the tile had one); the page's own frame (with the blur) takes
  over when the item arrives, a moment later.
- **Lists are kept in memory only, for this visit**, and cleared when you sign out or another account signs in; a reload
  starts fresh.
- **Just added keeps a quiet scrollbar on a laptop** rather than none, so a mouse can reach the last tiles.
- **Finding 4 needed no change**; finding 5 is guarded, not proven (it didn't come back).

### Checks

- Frontend 644 passed (8 new in `lib/v4Check.test.js`, 3 changed in `grow.test.js`, 1 in `collectionViews.test.js`);
  `npm run build` passes. Backend and DB: no change, not run again (930 and 476 at V4b).
- Browser walk after the fixes on Ethan's running app (read only: nothing saved): the timings above, the back link's
  name, and the phone frame's width.
- `/code-review low`: no findings. Paid runs: none, $0.
- `EditItemSheet.vue` was re-saved with LF endings in the working tree so `giversReview.test.js` reads it (its content in
  git is unchanged; not committed).

### Not checked, and not done

- A real phone, and the grows under reduced motion (unchanged code paths).
- Items in its other groupings, a set, an occasion's or a person's page keep no list in memory, so Back from an item to
  those may still skip its shrink (it no longer freezes for long).
- Ethan's two new asks are not built: reordering photos in Edit (first is main, with a star) and press and hold on tiles
  (select several, then move, remove or delete). Mockups first, per CLAUDE.md D.

### For Ethan to check

1. Tap a collection, then a thing: the grow should start the moment you tap, with no frozen second.
2. Press "‹ Nintendo": the photo shrinks back into its tile, where you left the list.
3. On your phone, an item with five or more photos: the page doesn't drag sideways.

**Model:** Opus. **Hours:** 1.0 (14:08 to 14:58: the walk, then the fixes; no pauses) (from session timestamps, pauses over 15 minutes removed). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.75 in the log (was 1.0). 32 minutes ran at the same time as V4c, so that time is split with that row. See [the overlap audit](log-overlap-audit.md).
