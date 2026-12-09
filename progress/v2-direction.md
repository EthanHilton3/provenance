## V2 + V3: the Showcase direction nitpicked and locked (done)

Branch `v2-direction`, from main (a separate worktree, since a batch run owned the main folder). Plan session: V2 and
V3 in the [sister-app plan](../docs/sister-app/00-SYNTHESIS.md#track-v-the-concept-round). No app code.
Migration: none. Intake prompt: unchanged.

### What was built

- **Six rounds on the private design canvas** (the same one as V1, owned by Ethan and not shared:
  <https://claude.ai/artifact/Xu9T4dX18zbnpPUqjwbc9R>). Its first page, "V2: one system (rounds 4 to 6)", is the
  result: a phone board of 14 screens, a laptop board of 4 pages and an icons board, each with a light and dark switch.
  The older pages (rounds 1 to 3, V1) are kept as history.
- **[docs/VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md):** every decision, the tokens (Ledger, Continuity's type,
  radii and motion, plus Provenance's tile, frame, bar and floating +), the logo and icon SVGs, the frame on a phone and
  a laptop, the shared components and each screen as a spec. The T and U sessions and S14 and S15 build from it.
- **The plan rewritten to match:** 00-SYNTHESIS gets "Decided 2026-12-03, in V2", new U1 to U4 and U7 rows, the
  schedule's wording and the open decisions closed; DESIGN.md's S14 and S15 are rescoped and re-estimated.

How the rounds went:

1. **Round 1:** the item page with Edit as a pull-up sheet (Ethan liked it), Collections drawn as the home tab.
2. **Round 2:** Ledger only for now; the bell jar with a gem (the sparkle reads as an AI-help button); no sets in the
   laptop rail, but the "photos waiting" notice stays.
3. **Round 3:** Collections back to being only your own groups (occasions and people stay on Items, as decided Dec 2);
   Sets as their own page; collections nested two deep; an item page that lists its sets and collections.
4. **Round 4:** one system: the same list top (search, filter button, quiet line) and one tile on every list, the same
   item page from every list, collection counts (Subcollections · Things · Sets), a Sets filter by completion, and
   first icon ideas in Continuity's TabIcon style.
5. **Round 5:** loose things only inside a collection (no grouping by set, no missing pieces there); foldable groups on
   Items; more icon ideas; how to add on each page.
6. **Round 6:** no Add tab; a floating + (hides on scroll) and a top bar on every page like Continuity's; the add-items
   sheet with four ways in; Review as a line on Items; the back row; the collection's + menu; New collection with a
   tick list; New set as find or make; laptop title buttons. Then the menu's icons became the box and the cabinet with a
   small plus badge, at Ethan's suggestion.

### Decided here (tell me if you want it the other way)

- **Picking things for a collection is a searchable tick list** (Ethan asked for my recommendation): it works for 150+
  things, shows what is already in, and needs no new pattern.
- **Wordmark sizes** follow Continuity's (19 px in the phone bar, 21 in the rail); the canvas drew 17.
- **The rail notice says "Review them"**, not "Review them in Add", since there is no Add tab.
- **Filter on a laptop opens as a panel under its button**, not a centred dialog.
- **The canvas's names are made up** (Anime and manga, Manga, Trigun, Board games, the Trigun set) and the Trigun
  covers are placeholders; the Pokémon Collector's Set was placed in Anime and manga to show "In collections".
- **The favicon and app icon** are the small jar on `side`; T1 checks the glass shows on both schemes and gives it an
  edge if not.
- **S14 builds the list top and the tile as components**, since it ships before U4; U4 then puts them on Items.
- **Re-estimates:** S14 from 2.5 to 4 plan hours (the nesting migration, counts, the + menu and picker on top of
  occasions, people and the share link); S15 from 2.5 to 4.5 (the Sets tab, its filter, find or make, the set page).
  U2 from 3.5 to 3 (no tray to build).

- **Everything planned before Dec 10 stays before Dec 10**, including all of the larger S14 and S15 (Ethan, Dec 3).

### Where it differs from the plan

- The plan had V2 settle the themes, the home tab, sheet or page, and the logo. It also settled the tabs (three, no
  Add tab), how adding works, Review, nesting and the item page, which changed U1, U2 and U4 more than the plan
  expected.
- V3 was "rewrite U3, U4 and the S14/S15 tab shapes"; U1, U2 and U7 needed rewriting too.

### Checks

- No code changed, so no tests ran.
- Every board was published to the canvas; none was opened or screenshotted after publishing (the canvas type asks not
  to verify unless asked). Ethan reviewed each round.
- Paid runs: none. **OpenAI spend:** $0.

### Not checked, and not done

- The light scheme was only seen on the canvas, not checked for contrast beyond 03 §5.3's table (T1's build check does
  that).
- The bell jar at favicon size was not drawn on its own.
- Whether a set someone makes is shared or private is left to S15 (`set_members.work_id` is required, so its pieces are
  works either way).

### For Ethan to check

1. Read [VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md) beside the canvas's first page: anything wrong or missing
   is cheaper to fix now than in T1.
2. DESIGN.md's new S14 and S15 scopes.

### Later

- Continuity's six themes in an Appearance picker; catalog cover art as an optional extra picture; a mascot.

**Model:** Claude Opus 5.5. **Hours:** 2.5 (Ethan's figure; the transcript's active time was about 2.0, with two
review pauses of 31 and 19 minutes left out). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 2.0 in the log (was 2.5). This session ran at the same time as the batch's check and the cloud push and phone test (45 minutes shared with the phone test), and that shared time is now split between the rows. See [the overlap audit](log-overlap-audit.md).
