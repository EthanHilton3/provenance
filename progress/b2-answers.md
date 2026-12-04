## B2 answers: Ethan's answers to batch run B2's questions (built, waits for Ethan's check)

Fix session on top of `u6-front-door` (batch run B2's last branch), 2026-12-04. Builds the answers Ethan gave to the
questions in the five B2 records (F7, T5, P2, R1, U6).
Migration: `20261204080000_added_photos_15.sql` (local only). Intake prompt: unchanged (v4).
Commit: see the branch. PR: none yet.

### What was built

- **Box sets on the scan page (F7):** a collection picked with no list from the box (the scan page, or a card the
  model left empty) ticks no film; the scan page says "Tick the films in your box. Or photograph its back with Add
  from photos: the films printed there are ticked for you." (`matchParts`, `SCAN_SET_HINT` in `lib/catalog.js`,
  CatalogMatch's `scan` prop). A release that already has films keeps them, so the next owner ticks nothing.
- **15 added photos on a card (T5):** the card (`MAX_ADDED`), the API (`MAX_EXTRA`) and `confirm_intake_job()` (a new
  migration that redefines it with 15, otherwise P1's function word for word) all take 15. The hint says "Add up to 15.
  These are for you; they aren't sent to the AI." VISUAL_DIRECTION §7 Items has a dated change.
- **A photo's barcode waits for "Use it" (P2):** the card shows the release found by barcode with **Use it** and **Not
  this one**; nothing is linked and Save waits until one is tapped. Use it puts the release's own format and edition in
  and makes the edition the usual question. Not this one drops the release and the barcode; Undo offers them again.
  The share box stays hidden while the hit is only offered (sharing would make a second release with that barcode).
  `hitState()` and `HIT_PENDING_HINT` in `lib/barcode.js`. The worker and the counters are unchanged.
- **Full price in US dollars only (R1):** the form has no currency picker ("The price new, in US dollars, …") and the
  API refuses any currency but USD. The database still takes any ISO code, so others need no migration later.
- **No IGDB credit (U6)** until video games have a catalog: the front page credits TMDB and Open Library.
- **Docs:** the five records' questions answered (and the decided-here lines they change marked), PROGRESS.md (the
  answers, the one question left, and two Later items: Provenance's own release database, built by its users, starting
  with a Plan session; price paid in other currencies), DEMO.md, the dated notes in BATCH_B2_PLAN.md.

### Decided here (tell me if you want it the other way)

- **Save waits while a barcode hit is only offered,** rather than saving it as an unlinked item. An unlinked save that
  shared the release would make a second release with the same barcode.
- **A failed job with a hit still uses it.** The AI read nothing, so the card is the hit's (as P2 built it) and there
  is nothing else to choose between.
- **All five changes are on `u6-front-door`,** not on each part's branch: the 15-photo migration must redefine the
  function from its newest version, and the branches merge in order anyway.

### Where it differs from the plan

- Ethan's answers change B2's plan in four places (box sets with no list, the hint's words, the hit's tap, the
  credits); each is a dated note in the plan or the spec.

### Checks

- DB 243 passed (1 new: a card takes 15 added photos; the 16th is refused), backend 623 passed, 15 skipped (2 new: CAD
  and GBP refused), frontend 294 (4 new in `lib/useIt.test.js`, plus changed tests for the scan page, the cap, USD only
  and the credits); `npm run build` passes. Each new or changed test failed before its change.
- Walk (local Supabase, fakes, OpenAI key blanked, a throwaway local user): the front page credits TMDB and Open Library
  only; Items shows the hint and both counters; a job made through the API with the drawn barcode photo and its code
  was answered by the fake UPCitemdb ("Test Pattern (Blu-ray)") and waits for review with that hit; the counters read 1
  of 200 and 1 of 20; a CAD full price is refused (422).
- **Not walked in the browser:** the Use it card, the 15-photo hint on a card, the price field without a picker and the
  scan page's line. Chrome's window was minimized (a zero-size viewport), so the on-device barcode read and then the
  page itself hung; the tests hold the wiring. Ethan's manual check covers them.
- Paid runs: none. $0.

### Review

None run: small changes to code that batch B2's reviews covered. Ethan's manual check is the next look.

### For Ethan to check

1. Add from photos with a real disc's back (barcode showing): the card says "Found by barcode …" with **Use it** and
   **Not this one**, and Save stays off until you tap one. Use it: the edition question comes up; save.
2. On a card, Add photo: the line says "Add up to 15. …".
3. An item's Edit with a shared release and no full price: one field, no currency picker, "in US dollars".
4. The scan page, a film box set whose release has no films yet: pick the collection; nothing is ticked and the line
   points to a photo of the back.
5. Signed out, the front page's footer: TMDB and Open Library, no IGDB.

### Later

- Provenance's own release database and user-suggested corrections (PROGRESS.md "Later"): a Plan session first.

**Model:** Opus. **Hours:** 0.5 (2026-12-04, 00:34 to 00:56, with the record). **OpenAI spend:** $0.
