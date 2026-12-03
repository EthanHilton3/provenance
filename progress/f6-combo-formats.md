## F6: two formats on one disc (built, waits for Ethan's check)

Branch `f6-combo-formats`, from main at bc93ef4. Builds [S13_FIXES_PLAN](../docs/S13_FIXES_PLAN.md) F6 (batch run, part 1).
Migration: `20261203081434_category_tree.sql` (local only; the cloud push waits for a Cloud/ops step or D2).
Intake prompt: v2 to v3.
Commit: see the branch (one code commit). PR: none yet.

### What was built

- **Two new disc formats:** Movies & TV › Discs offers "4K UHD + Blu-ray" and "Blu-ray + DVD"
  (`supabase/category_tree.json`), placed after the higher format of each pair. The description now says "combo packs".
- **A new kind of generated migration** (`scripts/build_category_migration.py`): a change to the tree goes in a new
  `<timestamp>_category_tree.sql`, written with `--new`. It loads the tree file into a temporary table, inserts any
  missing built-in category, updates the description and fields of any that differ (rows that already match are not
  rewritten), and then checks that the built-in tree is exactly the file. It never touches items. `--check` compares
  the newest one with the tree file; without a flag the script rewrites the newest one only while git does not track it.
- **The page reads a combo** (`optionFor`, `spelled` in `frontend/src/lib/intake.js`): "4K Ultra HD + Blu-ray",
  "Blu-ray & DVD" and "Blu-ray and DVD" are the combo; "or" and "/" still ask, as do three formats or a joined word
  that is not a format ("Blu-ray + DVD + Digital"). "4K UHD Blu-ray" written as one name is still 4K UHD, though its
  words are the combo's. A field without combo options asks, as before.
- **The one-tap Format question keeps working** with 7 formats: `MAX_CHOICES` is 7 (no other pick-list has 7).
- **Store listings** (`combo_in`, `hints` in `backend/app/upc.py`): two formats named apart in the title
  ("4K Ultra HD + Blu-ray + Digital", "Blu-ray/DVD Combo Pack") offer the combo. Only the title counts, so a store
  category like "DVD & Blu-ray Players" adds nothing. A combo counts as a film for the kind.
- **Shared format spellings** (`norm_format` in `backend/app/embeddings.py`): two formats joined by "+", "&", "/",
  "and" or "with" are the combo when they are its parts; `combo_of` in `upc.py` is shared by both.
- **Prompt v3** (`backend/app/ai.py`): the combos reach the Formats list from the category fields, and one line says a
  case with discs of two formats is the listed pair, only when the case shows both.

### Decided here (tell me if you want it the other way)

- **The migration upserts the whole tree, not only Discs.** One generated file per tree change, checked against the
  file, is simpler and safer than a diff against an older tree; rows that already match are not rewritten, so only
  Discs changes on the cloud. Renames, moves and deletes stop it (they need a hand-written step, as on Nov 25).
- **The Nov 25 redesign generator is gone from the script.** Its migration is history, kept and tested as before
  (`tests/db/test_category_redesign.py` replays the file); git has the old generator.
- **Option order:** 4K UHD, 4K UHD + Blu-ray, Blu-ray, Blu-ray + DVD, DVD, HD DVD, Other.
- **Three formats in one listing** ("4K UHD + Blu-ray + DVD") offer 4K UHD + Blu-ray: there is no option for three,
  and the listing's format is a hint the owner checks. On the page the same words ask instead.
- **"Blu-ray + DVD + Digital" from the model asks** (F1's rule: a join with something that is not an option asks). The
  same words in a store listing or a shared format give the combo.
- **"/" asks on the page but is a combo in a listing or a shared format:** the model writes "/" when it can't tell
  which; a listing or a saved format states what is in the case.
- **`MAX_CHOICES` went from 6 to 7** rather than a special case for Format.
- **`TEXT_VERSION` stays v1:** the embedded text changes only for combo spellings, and the cache key hashes the text.
- **The F1 fake card is unchanged** ("4K UHD or Blu-ray; not visible" still asks, now with the combos in the question).

### Where it differs from the plan

- The plan named only Discs and the four code places. The generator change also touched `README.md` (how to write the
  next tree migration). CLAUDE.md E still says "Regenerate with ... (`--check` ...)": with this change a new tree
  migration needs `--new`. Left for Ethan, since CLAUDE.md is his.

### Checks

- DB 135 passed (16 new: the tree migration on the cloud's tree, only Discs rewritten, twice changes nothing, a new
  category is added, a rename or extra built-in stops it, the script's `--new`, `--check` and rewrite rules, and the
  duplicate rule with combos), after `npx supabase db reset`. Backend 381 passed and 14 skipped (live tests) (30 new:
  combo spellings, listings, the prompt from the real tree). Frontend 101 passed (6 new); `npm run build` passes.
- By hand, not in a browser: the real app in-process against local Supabase, fake model, fake embeddings, no catalogs,
  no ports. The API listed 7 Discs formats; the fake worker's green card (prompt v3) left Format empty, and the page's
  own code asked "Format?" with all 7; tapping 4K UHD + Blu-ray made a shared release with that format and the confirm
  saved the item with it. The same title as a plain Blu-ray made a second release (not offered as a duplicate); the
  same combo spelled "4K Ultra HD + Blu-ray" was offered as the first release; Blu-ray + DVD made its own. Local data
  was reset afterwards.
- Paid runs: none.

### Not checked, and not done

- A browser walk (the chips row with 7 formats at phone width), the barcode flow with a combo listing (unit tests only),
  the real model with prompt v3 (F3 measures it), a real phone, light mode.
- The cloud: the new migration is not pushed. It needs a dry run and Ethan's yes, in a Cloud/ops step or with D2.
- No three-format option ("4K UHD + Blu-ray + DVD"); such a set is saved as 4K UHD + Blu-ray or Other.

### For Ethan to check

1. A green photo with the fake worker: the Format question shows 7 chips, including 4K UHD + Blu-ray and Blu-ray + DVD,
   and they fit at phone width.
2. Before the cloud push: `npx supabase db push --remote --dry-run` lists only `20261203081434_category_tree.sql`.
3. CLAUDE.md E: change "Regenerate with ..." to `--new` (see "Where it differs from the plan").

**Model:** Opus. **Hours:** pending (batch run; the orchestrator measures them). **OpenAI spend:** $0.
