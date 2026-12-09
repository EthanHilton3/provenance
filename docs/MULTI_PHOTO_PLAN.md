# Several photos of one item: plan (P1)

*Written 2026-12-03 for Ethan, after the F6/F3/D1 batch run. Status: decided by Ethan (A with B always available, as
soon as possible). Changes are dated lines here, not rewrites.*

*2026-12-03: built as P1 in batch run B ([record](../progress/p1-multi-photo.md)). The daily limit counts photos; the
worker's photo read, not the claim, returns a job's photos in order; "Add photo" attaches on confirm.*

**Goal:** the front and back of a book, film or game go to the AI together, so it can read the back too (barcode,
ISBN, format logos, edition), and they become one item with every photo on it. Today one photo is one job is one card,
and extra photos can only be added by hand after saving, so the AI never sees the back.

## 1. Decisions

- **Made (Ethan, 2026-12-03):**
  - **A: group before sending.** You mark 2 to 4 photos as one item before uploading. They go to the AI in **one** call
    and give one card.
  - **B, always available: "Add photo" on the review card.** It adds a photo the AI doesn't read, which also works for
    single-photo cards.
  - **As soon as possible:** before D1's real import, so the recorded cards for Ethan's collection use it.
- **Defaults (they stand unless Ethan says otherwise):**

| # | Default | Why | The other way |
|---|---|---|---|
| 1 | **Up to 4 photos in one AI call** | Front, back, spine and one detail covers a case or a book; each photo adds cost and time | No cap (slow, costly), or 2 (front and back only) |
| 2 | **Only "one item" photos can be stacked**; a shelf photo ("many items") stays one photo per job | A shelf already shows many items; stacking shelves needs a different prompt | Stack shelves too (after Dec 10, if ever) |
| 3 | **The first photo is the main one**; the card's photo strip can change it | It is the one you shot first, usually the front | Ask the AI to pick (it guesses) |
| 4 | **Nothing is grouped for you.** Photos are stacked only when you say so | CLAUDE.md E: nothing is chosen for the user. Photos taken seconds apart could be suggested as a stack later, as a question | Group automatically by time taken |
| 5 | **The AI is told which photo is which**, by order only ("photo 1 of 3"), and to read all of them for one item | Simple, and the prompt stays one schema | Labelled roles (front, back), which need a tap per photo |
| 6 | **Today's screens get the controls now, in plain form;** U2 and U5 restyle them in the new design after Dec 10 | Lets D1's import use stacks before Dec 10 without waiting for the redesign | Build only in U2 and U5 (after Dec 10). **U2 built the sheet's "Photos to read" step (2026-12-07);** U5 does the review card |

## 2. What it looks like (how it's made clear)

- **The "Photos to read" step of the Add items sheet says how it works in one line** (built in U2; it was the Add from photos page): "Each photo is its own item. Front and back of one thing? Stack them."
- **Camera:** after each shot, two buttons: **"+ Another photo of this item"** and **"Next item"**.
- **Library:** pick photos, then tap **"Same item"** to stack the selected ones. A stack shows as one tile with a
  count badge; tap it to unstack.
- **Waiting list:** a stack is one row, "3 photos · 1 item", with the main photo as its thumbnail.
- **Review card:** a photo strip with every photo, the main one marked and changeable, and **"Add photo"** (B).
- **The saved item:** all its photos, the main one first.

## 3. What exists, and what changes

- **Already there:** `photos.intake_job_id` (with the same-owner key) links a photo to its job, so one job can own
  several photos; **no new table is needed.** Items already hold several photos.
- **Database (new migration, never edit one):** `create_intake_jobs()` takes stacks (a list of photo lists, each at most
  4 and only in single mode) and keeps their order, the claim and job-photo reads return every photo in order, and
  confirm copies each of a job's photos onto the item with the first as main. Grants and the RLS on photos are
  unchanged. DB tests: order kept, the cap, a stack refused in group mode, another owner's photo refused in a stack,
  confirm copies all.
- **API:** `POST /api/intake/jobs` takes stacks; a job's reply lists its photos (signed URLs) in order. "Add photo" on
  the card uploads the photo and attaches it to the item on save (or right after it, through the existing
  `POST /api/items/{id}/photos`).
- **Worker and prompt:** `propose()` sends each photo of the stack in one call (768 px each, as F3 decided), and the
  prompt says they are one item. `PROMPT_VERSION` 4. The fake model answers a stack by its first photo.
- **Importer (D1):** a job in the manifest lists `photos[]` (each `file`, `sha256`) instead of one `photo`; the
  offline test covers it.

## 4. Tests, eval and cost

- Every suite and `npm run build`; DB tests after `npx supabase db reset`; a browser walk with the fake worker (a stack
  of 3, unstack, change the main photo, "Add photo" on a single card).
- **Eval (paid, about $0.10):** the S13 26 singles at prompt v4, to check nothing got worse (F3's run cost $0.075). Stacks
  are only measured if Ethan shoots **6 to 10 front-and-back pairs** with an answer key (about $0.02 more); D1's photo
  shoot is a good time. Stop and ask past $0.40.
- **Cost per item:** a stack pays for every photo's image tokens in one call: well under a tenth of a cent an item at
  768 px. P1 measures it.

## 5. Risks

- More photos in one call can make the AI mix details from different things if a stack is wrong. The card shows every
  photo, so it's visible before saving.
- The prompt change can move other scores; the eval re-run checks that before D1 records cards.
- The upload screen grows controls before the redesign; U2 and U5 replace them, so keep them plain.

## 6. Order and hours

| Part | What | Plan h | Model | When |
|---|---|---|---|---|
| P1 | The migration, API, worker and prompt v4, the importer's `photos[]`, the plain controls on today's Add screen and card, the eval re-run | 3 | Opus | Dec 4, after the F6, F3 and D1-tooling branches merge; **before D1's import** |
| (U2) | Stacking in the new add-items sheet and Review (V3 replaced the Add tab with a floating +) | +1 | Sonnet | After Dec 10, inside U2 |
| (U5) | The photo strip and "Add photo" in the new card | +0.5 | Sonnet | After Dec 10, inside U5 |

To make room on Dec 4–5, T3 and T4 polish gives way first (the cut order already starts there).

## 7. Build prompt

Model: Opus. Reasoning: high.
```
P1: several photos of one item (A stacks, B "Add photo")
Build session. Branch p1-multi-photo from main (after f6-combo-formats, f3-eval and d1-import-tool merge). Opus.
Build docs/MULTI_PHOTO_PLAN.md (all of it is short), with CLAUDE.md, PROGRESS.md and DESIGN.md "Data model (ERD)".
New migration (never edit one); prompt v4 and the eval re-run (about $0.10; stop and ask past $0.40). Local only, no cloud push.
Stop after the Definition of done (CLAUDE.md G, /code-review high); propose the commits and wait.
```
