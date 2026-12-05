## Plan: Ethan's check of batch C, mockups and batch run C2 (done)

Branch `plan-batch-c2`, on batch C's `s15-set-page` at 311efcd, merged with main after the D5 logs. Plan session, no app code.
Migration: none. Intake prompt: unchanged (v4).

### What was done

- **Ran batch C for Ethan to test on his laptop**, all local and $0: local Supabase, the backend, the fake worker and
  the fake TMDB, Open Library and UPCitemdb, with environment variables pointing every service at the local fakes (no
  `.env` opened). Made a throwaway local account and filled it through the D1 importer (`--fake-catalogs
  --fake-embeddings`): 13 items, 3 people, 5 occasions, with near-duplicates to merge. The phone was not tested: the
  frontend on a phone signs in to the database directly, and a public tunnel to local Supabase (whose admin key is the
  well-known local one) was refused by the permission check, rightly; the real-phone pass waits for the cloud.
- **Checked his two bug reports against the database.** Thank-yous lost in a merge: not the merge (it never touches
  them; the Lord of the Rings tick was made a minute before), which is his point that a tick is too easy. A TMDB
  collection not counting the box he owns: a real bug in S15a (its films were made as new shared works with no TMDB
  ids), now CK1 item 1.
- **Mockups** on a design canvas ("batch C check", seven phone boards, Ledger tokens): the two kinds of cover, the
  shared link as a collection page with a collection inside opened, a collection's Everything inside with its sort
  sheet, the Sets filter's Done ticks and All default, an occasion's page with opt-in thank-yous (to send, sent folded,
  select several) and the confirm with its date. Revised four times from his notes; **approved**.
- **Spec changes, dated 2026-12-04**, in [VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md): §6.2 the collection cover,
  §6.3 two fold buttons, §7 A collection (Show switch, Filter and sort with Arrange by and Order, the cover sheet), the
  shared page (now the same layout as a collection, confirmed), §7 Items (occasion pages show every thing; thank-yous
  opt-in, dated, confirmed, several at once; two new kinds; Merge into… with nothing chosen), §7 Sets (default All,
  Done ticks).
- **[BATCH_C2_PLAN.md](../docs/BATCH_C2_PLAN.md):** three stacked parts (CK1 fixes and small changes, CK2 thank-yous,
  CK3 cover upload, Everything inside and the shared link), each Opus-built and reviewed at high, $0, about 4.5 agent
  hours. The batch run prompt is below.

### Ethan's answers (2026-12-04)

- Thank-yous start on for weddings, showers and graduations (two new kinds); an uploaded cover fills the tile and
  chosen things make a 2 × 2 grid; mockups first; the fixes go on a new branch on top of batch C's.
- A collection sorts by **Arrange by** (Collection, Category, Item) and **Order** (A to Z, Z to A, newest, oldest), in
  the same Filter and sort sheet as everywhere; **only sort for now**, U4's filters join later.
- Sent thank-yous stay as a folded record; "to send" folds too; several can be marked at once.
- An occasion's page shows every thing in it; the thank-yous are a separate section.
- The shared link can show everything inside, as the real page does.
- A collection can show **everything inside** at once, tagged with where each thing is (his idea in the check).

### Decided here (tell me if you want it the other way)

- **The fixes are a batch run (C2) in three parts**, so each review sees one diff, as in batch C. Since batch C and
  this plan were merged the same evening (on Ethan's word), C2 starts from main rather than on top of `s15-set-page`.
- **Cover things move to their own table** (any thing from the collection or below, rank 1 to 4), since
  `collection_items.cover_rank` can only name things directly inside.
- **Several thank-yous at once is all or nothing**: a version conflict on any saves none and says which.
- **The shared link opens collections inside at `/s/<token>/<id>`**, refused like a wrong token for an id outside the
  shared tree.
- **Sets keep the three-photo mosaic**; only collections change to 2 × 2.
- **The test account's mistakes** (Trigun names, The Hobbit as a children's book) are test data only; C2's walks seed
  the right names.

### Still for Ethan (in the plan)

1. Which sets count everywhere: only sets on his Sets tab (recommended) or every set.
2. "Remove from this collection" on the item page's In collections (recommended).
3. A "From" picker for givers on the add form, Edit and the review card (recommended in CK2).

### The batch run prompt

Model: Opus. Reasoning: high.

```
Batch C2: the changes from Ethan's check of batch C
Batch run, unattended (CLAUDE.md K). Branches stacked in order from main: c-check-fixes, c-check-thanks, c-check-views. Opus lead.
Read CLAUDE.md, PROGRESS.md, docs/BATCH_C2_PLAN.md (each part, "Ethan's answers this plan needs", "Done, for each part"), docs/BATCH_C_PLAN.md intro, DESIGN.md "Data model (ERD)", and the VISUAL_DIRECTION.md sections each part names (give them to both subagents).
Parts CK1, CK2, CK3, one at a time: Opus builders and Opus reviewers at /code-review high; G 1 to 4 per part; timestamp each part. Cap $0: fakes only, no live tests, no cloud push.
Stop on tests broken after two fix attempts, a paid call, or a choice that is Ethan's. End with one report (K) and propose the pushes and PRs; wait.
```

### Not checked, and not done

- No app code, so no tests run. The phone was not tested (above).
- The canvas is private to Ethan; its boards are described in the spec, not linked from this public repo.

### For Ethan to check

1. Answer the three questions above (they change CK1 and CK2), then start batch C2 with the prompt.
2. Batch C's five PRs and this plan's were pushed and merged on his word (2026-12-04).

**Model:** Opus. **Hours:** 0.5: 18:00 to 18:30 MST on 2026-12-04 (mockups, spec and plan; his testing before it,
16:55 to 18:00, is logged on S15b's row as the batch's review time, per CLAUDE.md K), rounded up (session timestamps).
**OpenAI spend:** $0.
