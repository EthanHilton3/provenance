## T5: the look picks (built, waits for Ethan's check)

Branch `t5-look-picks`, stacked on `f7-set-films` (batch run B2). Builds [BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) "T5: the look
picks", to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §1 "Changed 2026-12-03, after batch B", §2.1, §5.1 and §5.2.
Migration: none. Intake prompt: unchanged (v4).
Commit: see the branch. PR: none yet.

### What was built

- **Sheet header is Continuity's.** The title at the left (Fraunces, `text-xl`, semibold; it wraps and is never cut) and a round
  close button at the right: 44 px, `rounded-full bg-chip text-text hover:bg-raised`, the `close` icon at 18 px stroke 2.2,
  `aria-label="Close"`. No "Cancel" text in the header. It is hidden while the sheet is saving (`dismissible` off) and when only
  Escape closes it (`closeWith="escape"`). The same header serves the phone sheet, the laptop dialog and the Edit panel. The old
  Cancel-left, title-centred bar is gone: the `header` and `closeLabel` props too. `ConfirmSheet` keeps its two bottom buttons
  and leaves the round close off (`show-close` false). `/kit`'s Escape-only sheet no longer passes `close-label`.
- **Edit panel:** no code change; it already blurs and dims the page behind (§5.2's words were fixed in the spec).
- **Faint, more contrast:** light `#5E645C` (94 100 92, a touch darker), dark `#9795A1` (151 149 161, a touch lighter), in `theme/schemes.css`. `faint` on
  `raised` is 4.57 (light) and 4.60 (dark). **`scripts/check_colors.mjs` no longer exempts faint on `raised`:** every text role is
  held to 4.5:1 on ground, card, field, chip, flag and raised (`npm run build` passes). 03 §5.3's two values, its "lowest pairs"
  line and its token-file draft are updated, marked "changed 2026-12-03".
- **The hints** (words in `lib/hints.js`, one place for the screens and the test):
  - Add from photos: the explainer is now "Each photo is its own item. Front and back of one thing? Stack them. Front and back is
    enough to identify it. Add detail photos later, on the card."
  - The camera, beside "+ Another photo of this item": "1 of 4 · front and back is enough", counting up to 4
    (`stackSize` in `lib/stacks.js`; at 4 it still says "That's 4 photos, the most for one item.").
  - A review card's Add photo slot: "Add as many as you like. These are for you; they aren't sent to the AI." (always shown
    under the photo strip unless the card is already saved; the old "Added photos are saved with the item. The AI doesn't read them."
    is shortened to "Added photos are saved with the item." and shown when there are added photos).
  - Items' Scan a barcode card gets a second grey line, "Most exact, if it has one." (the only place a scan is offered today).
- **Thumbnails stay 58 px:** no change (T4 did it).
- **Tests:** `lib/lookPicks.test.js` (7: the faint values and ratios, no exemption in the check, 03's row, the hint strings, `stackSize`,
  the screens show them, only Items offers a scan) and `lib/sheets.test.js` (the old header test replaced by two: dialog shape, and the
  header's parts: no Cancel text, no centred title, the close button's size, shape, colours, icon and label, hidden when not
  dismissible, ConfirmSheet has none). `checkColors.test.js` follows the new dark faint value.

### Decided here (tell me if you want it the other way)

- **The scan hint is a third line on Items' card** (name, "Movies, games and books: the card appears at once", then "Most exact,
  if it has one."), not a replacement of the second. It wraps instead of being cut. If you want it to replace the second line, say so.
- **ConfirmSheet has no round close button** (its Cancel is right under the message), though Continuity's has one. The plan says it
  keeps its two bottom buttons.
- **The review card shows the "aren't sent to the AI" line always**, not only once a photo has been added, so a person reads it before
  adding.
- **The camera's count is the number of photos in that stack including the one just taken** ("1 of 4" after the first shot).
- **`showClose` stays as a Sheet prop** (for ConfirmSheet) rather than a second mechanism.

### Where it differs from the plan

- T4's record, 03 S23's "as built" text and PROGRESS.md said the header was Cancel-left, title-centred, "becoming Continuity's in
  T5": fixed to say it is Continuity's now. T4's two "question for Ethan" lines are marked answered.
- DEMO.md's "The line" step has the longer explainer.
- The spec's Add items sheet (U2) gets the same words; U2 is not built, so only today's screens changed.

### Checks

- DB 179 passed (unchanged; no database change), backend 552 passed and 15 skipped (unchanged), frontend `npm test` 229 passed (217
  before; 12 new, 8 of them before the review: 7 in `lookPicks.test.js`, and `sheets.test.js` went from one header test to two), `npm run build` passes
  (check_colors ok, with faint on `raised` checked).
- **Browser walk** (local Supabase, `EMBEDDINGS_FAKE`, backend 8001 and frontend 5174, no worker, nothing paid; Chrome at a
  1920 px viewport (the window would not narrow), a 386 px same-origin iframe for the phone; dark by the device, light by
  `data-scheme="light"`):
  - `/kit` at laptop width, dark: "Add to a collection" is a 560 px dialog; the title starts 20 px in at the left (Fraunces), the close
    button is at the right, a 44 by 44 circle (`border-radius` 9999 px, `chip` fill), `aria-label="Close"`, and the header has no
    "Cancel". The Edit panel is 480 px at the right edge with a round close. The Escape-only sheet and the saving sheet have no close
    button. Escape closed the top sheet.
  - Light (`data-scheme="light"`): the Edit panel over the page, blurred and dimmed behind, with its round close; `--faint` reads `94 100 92`
    (dark reads `151 149 161`).
  - At 386 px: a bottom sheet with the handle, radius 28 on top, the title at the left and the 44 px close at the right.
  - An item's Delete (⋯ then Delete): the alert dialog has the title, the message, a Delete button and a Cancel button, **no round
    close**, and **focus on Cancel**. Escape cancelled it. **Nothing was deleted.**
  - Add from photos: the new explainer shows. I simulated camera shots with generated PNGs (no upload): the line beside "+ Another
    photo of this item" read "1 of 4", "2 of 4", "3 of 4", then at four the "That's 4 photos" line. Nothing was uploaded or read.
  - Items: the Scan a barcode card shows "Most exact, if it has one." on a second grey line.
- Paid runs: none. $0.

### Review

`/code-review medium` (fresh Opus): 6 findings, 6 fixed. Frontend `npm test` 229 passed (225 + 4 new in `lookPicks.test.js`), build passes.

1. **Important:** the hint says "Add as many as you like" but the backend takes at most 10 added photos (`MAX_EXTRA`) and the slot had no
   cap, so an 11th failed on Save with no message. `MAX_ADDED = 10` and `canAddPhoto` are in `lib/stacks.js` (a test reads the backend's
   `MAX_EXTRA` so they cannot drift); at 10 the Add photo slot goes and the line reads "That's 10 photos, the most for one card."; a
   stray 11th file is ignored. Test: the cap, the hint and the card's wiring.
2. (Nit) the spec puts "Front and back is enough…" under the photo option on Items too: Items' Add from photos card has it (muted, also
   when photos are waiting). Test: the string is on that card.
3. (Nit) the dark faint is lighter, not darker (that is what raises its contrast): the comment, the test title and PROGRESS.md say so.
4. (Nit) 03's role table still had faint `#8E8C98`: that row now names Provenance's two values; its §5.3 row says light darker, dark lighter.
5. (Nit) PROGRESS.md said T5 added the Edit panel's blur: reworded (it was already built; only the spec's words changed).
6. (Nit) `stackSize` sat between `canAddTo` and its doc comment, and the intake page said "4 photos" literally: `canAddTo` uses
   `stackSize`, and the line uses `MAX_STACK`. Test: both.

### Questions for Ethan

Answered 2026-12-04 ([b2-answers](b2-answers.md)): a card takes **15** added photos (the card, the API and a new
migration), and the hint says "Add up to 15. These are for you; they aren't sent to the AI." Where "Most exact, if it has
one." sits is Ethan's to judge in the manual check.

### Not checked, and not done

- A real phone: the faint grey and the round close in the hand, the real swipe, the keyboard pushing a sheet up.
- The review card's new line was not seen in the browser (it needs a job through the worker); it is held by the test and the template.
- Dark at 386 px (the iframe followed the page's light setting after I switched it; dark was checked at laptop width, and the two share
  every role). The 320 px width. A very long sheet title wrapping (the title wraps by its classes; not tried with a long one).
- The spec's Add items sheet and the item page's Edit (U2, U3) are not built, so their new words and header are not there yet.

### For Ethan to check

1. `Set-Location frontend; npm run dev`, then http://localhost:5174/kit: each sheet has its title at the left and a round close at the
   right; the saving and Escape-only sheets have none; the Edit panel dims and blurs the page behind it.
2. An item: ⋯, Delete: two buttons, no round close, focus on Cancel. Cancel it.
3. Add from photos: the longer line; take a photo, and "+ Another photo of this item" shows "1 of 4 · front and back is enough".
4. Items: Scan a barcode has "Most exact, if it has one." under its line. Is it better replacing the other line?
5. On your phone, in light and dark: is the palest grey text (labels, notes, placeholders) readable now?

### Later

- U2 (the Add items sheet) and U3 (Edit) use the same header and the same words.

**Model:** Sonnet. **Hours:** 0.25 (batch run B2, agent time 18:47 to 18:59 on 2026-12-03). **OpenAI spend:** $0.
