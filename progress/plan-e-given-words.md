## E-words: "Given" means one thing in batch E and the gifting plan (done)

Branch `plan-e-given-words`, from main at e385adf. Plan session (docs only, no app code). Edits
`docs/BATCH_E_PLAN.md`, `docs/GIFTING_CAPTURE_PLAN.md` and the batch E design canvas's E5 page.
Migration: none. Intake prompt: unchanged.

### What was changed

- **One meaning for Given:** you gave the thing away (GC1). Batch E used "given" for a thing that came to you as a gift;
  now how a thing came is **Bought** or **A gift**, and when it came is **Got it**. A short note at the top of
  `BATCH_E_PLAN.md` says so, and GC1 gains a matching "Words" bullet.
- **E5:** the split "Bought or given" is **Bought / A gift** (series **Bought** and **A gift**); the tapped bar reads
  "9 gifts, 5 bought"; the colours line and the mockup list use the new names.
- **E2:** "Got it" is said to mean when it came to you, bought or a gift, never Given. The sort "Newest logged" now
  reads **Newest added**, as the plan's own words list and the canvas's E2 note already had it.
- **Hidden unless Show says so:** E2, E4 and E5 each say that given, sold and gone things are hidden and not counted
  unless Items' Show filter (Have · Given · Sold · Gone · All) takes them in; E5 says a given thing, when shown, counts
  in the month it came to you. E6 links GC1's lending row (a given thing can't be lent; "Sam keeps it").
- **Links both ways:** batch E links GC1 from its top note and from E2, E4, E5 and E6; GC1 links E2, E4, E5 and E6 from
  its words bullet, its lending row and a new row for batch E's views. GC1's list of reads that take the filter adds
  batch E's reads that are in by then (place counts and pages, the When chart, Lend).
- **The canvas** ("Batch E mockups", E5 page): the timeline board's split button, legend and tooltip now say
  "Bought / A gift", "A gift" and "9 gifts · 5 bought"; the E5 sticky note uses the new words and says what Show hides.
- **PROGRESS.md:** one line under batch E in Later.

### Decided here (tell me if you want it the other way)

- **"Newest added", not "Newest logged"** for the `created_at` sort: two places already said "Newest added" (the
  plan's words list and the canvas), and it matches "Just added". The answers table keeps "newest logged" as said.
- **Lend skips a given thing**, also in Select, when Show has brought given things back into Items.
- **A given thing's past loans stay** in its history and on the Lent out page.
- **The tooltip says "9 gifts"** (a plural of "A gift") rather than "9 a gift".

### Open, for the E5 mockups

- The When chart has its own **Show** (Things · Spent · Full price), and Items' Show filter would sit on the same
  screen. One of them needs another word; written as open in E5 and on the canvas note.

### Checks

- Every link added between the two plans was checked against the headings (all resolve).
- A grep of `BATCH_E_PLAN.md` for "given" leaves only "given away" uses (and "answers were given").
- `VISUAL_DIRECTION.md` section 9 is "Open, and later" and has no words for this; the spec has no "Given", "Bought" or
  "A gift" today, so it is unchanged. The E5 words go into the spec with the E5 mockup picks.
- No tests: docs and a canvas only.

### Not checked, and not done

- The canvas change was not looked at in a browser (three text swaps of the same length or shorter in a 330 px row).
- E2's board (the Filter and sort sheet) is not drawn on the canvas, so Show's place above Sort is in words only.

### For Ethan to check

1. Open the canvas's E5 page: the split reads "Bought / A gift", the legend "A gift", the tooltip "9 gifts · 5 bought".
2. Read E5's open line on the two Shows and pick a word for one of them when the E5 mockups are picked.

**Model:** Opus 5.5. **Hours:** 0.25 (06:41 to about 06:50 UTC, rounded up). **OpenAI spend:** $0.
