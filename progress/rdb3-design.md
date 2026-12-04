## RDB3: release database design (done, waits for Ethan's read and his 11 answers)

Branch `rdb3-design`, from `rdb1-sources`. Part 2 of RDB batch 1 (batch run, CLAUDE.md K). Plan session: no app code,
no migration (SQL appears only as sketches in the doc). Intake prompt: unchanged.

### What was done

- **[RELEASE_DB_DESIGN.md](../docs/RELEASE_DB_DESIGN.md):** what a release and a work are per kind (A2, A3); the data
  model as SQL sketches (sources registry and per-fact sources, one `catalog_edits` history for every shared table with
  suggestions as states, identifiers side table with several barcodes per release, merges with tombstones and
  splits, contents, companies, pictures, full price with date and source) and how today's columns map without
  editing old migrations; size at 10k, 1M and 10M releases; editing and moderation (field risk, the new-user rule,
  the review queue, rate limits, undo, report, block, AI suggestions, verified, imports vs people, cards as edits,
  what a look-up may store); editor privacy in RLS terms; takedowns; draft contributor terms for a lawyer; the ERD
  after the change; nine migrations in build order; 11 questions for Ethan with trade-offs.
- **[RELEASE_DB_QUESTIONS.md](../docs/RELEASE_DB_QUESTIONS.md) "Answers":** an RDB3 subsection listing what Ethan
  confirms.

### Decided here (tell me if you want it the other way)

The doc's "Decided here" list has 16 items; the ones with most reach:

- **One history table (`catalog_edits`) for every shared table,** a suggestion and an applied edit being one row in
  two states; a trigger records field changes, so today's write functions keep working until each is upgraded.
- **One barcode, one release;** new art under the same barcode is a variant noted on the owner's private item.
- **TV seasons are child works; a game is one work across platforms; books follow Open Library; a durable good's
  work is its model, optional.**
- **"A few" approved edits is 5.** Unreviewed suggestions expire after 180 days; nothing is applied by waiting.
- **Imports never overwrite a value a person set;** they file a suggestion.
- **Embeddings only for releases with no barcode or ISBN, and user-made ones,** because disk and memory, not money,
  limit size.

### Checks

- No code, so no test runs. Schema claims checked against `supabase/migrations/` by the reviewer.

### Review (a fresh reviewing agent): 7 important, 9 nits; all fixed but one nit

1. **Important:** a new user's card made releases and filled fields at once, bending "a new user's edits all wait";
   now Ethan's question 1, with both options' trade-offs.
2. **Important:** second barcodes would have broken scanning and `create_user_release()` (`on conflict (barcode)`);
   both now look up the identifiers table first.
3. **Important:** merges kept the tombstone's barcode and missed wishlist and intake links and stale ids in open
   cards; now the barcode moves, every private link moves (recorded for undo), and confirm resolves merged ids.
4. **Important:** R1's fill-once price would have filed suggestions without asking; it stays fill-once, and a
   suggestion needs the owner's yes.
5. **Important:** the per-transaction edit setting under PostgREST pooling: now set inside the writing function,
   transaction-local, read with `nullif(..., '')`.
6. **Important:** purge reset person-corrected fields and deleted IDs we may keep; fixed. Races on approve, apply,
   merge and rate limits now lock.
7. **Important:** privacy: `verified_by`, `verified_at` and per-fact `confirmed` dates would reveal ownership; not
   granted to users. Also notes today's `releases.updated_at` grant is precise to the second.
- Nits fixed: cover photos need a new terms version; gtin trigger function; identifier indexes; `msrp_as_of` in one
  place; `similar_releases()` skips tombstones; hiding clears the barcode; missing Pros; a repeated block.
- Not fixed (left for the build): A2's "one barcode on two products, the scan asks" has no mechanism yet; rare.

### Not checked, and not done

- Supabase plan limits and the embedding price are assumed and marked "to be confirmed". Sizes wait for RDB4's
  measured bytes per row.
- The doc is about 980 lines, over the planned 400 to 600, mostly SQL sketches and the ERD.

### For Ethan to check

1. Answer the 11 questions in `RELEASE_DB_DESIGN.md` section 10 (question 7, the Supabase plan, decides RDB5's shape).
2. Read the draft contributor terms (section 8) before a lawyer does.

**Model:** Opus (building and review agents). **Hours:** 0.5 (12:22 to 12:39). **OpenAI spend:** $0.
