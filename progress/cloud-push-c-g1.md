## Cloud push: batch B2's, C's, C2's and G1's migrations (done)

Branch `cloud-push-c-g1`, from main at 778b73c. Cloud/ops session, which started as a question: why the local app
loaded nothing.
Migrations: 20 pushed to the cloud on 2026-12-07 on Ethan's yes, `20261203230000_barcode_photos.sql` through
`20261204224000_auth_delete_triggers.sql`. Intake prompt unchanged.

### What happened

- **Cause:** the backend's settings point at the cloud database, not local Supabase (checked with
  `settings.supabase_is_local`, without opening `.env`). Main's code, since batch C, C2 and G1 merged, reads
  `item_givers` and `people_summaries()`, which the cloud did not have. Every list on Items showed a "could not find …
  in the schema cache" error instead of things. The servers and the local database were fine.
- **Dry run** (`npx supabase db push --remote --dry-run`): 20 migrations, no seeds, no roles. The statements that run
  once and touch existing rows were read before the push: G1 copies each item's giver and thank-you into
  `item_givers` before dropping `items.giver_id`, `thank_you_sent` and `thank_you_sent_on`; CK1 copies cover picks into
  `collection_covers` before dropping `collection_items.cover_rank`, and relinks TMDB collection sets, deleting only
  duplicate works nothing uses; CK2 fills `occasions.thank_yous` from the kind.
- **Push** (`npx supabase db push --remote --yes`), 15:55 to 15:56: all 20 applied, exit 0. A second dry run says the
  remote database is up to date (31 migrations).

### Decided here (tell me if you want it the other way)

- **PROGRESS.md now says a merged migration breaks the local app against the cloud until it is pushed.** This was
  the second time; pushing soon after each merge avoids a third.
- **The older "(local only)" notes in PROGRESS.md are now "(in the cloud)"**, for all 31 migrations.

### Checks

- Browser walk (local frontend and backend, cloud database, laptop width): Items loads with no error boxes; Items by
  Person shows "Not a gift" and "2 photos waiting for you". Nothing else was walked.
- No tests run: no code changed. Paid runs: none.

### Not checked, and not done

- The moved data was not compared row by row: givers and thank-yous per item, collection covers, the repaired sets.
- No other screen was opened against the cloud after the push.

### For Ethan to check

1. Open a few gifts that had a giver: From shows the same person, and a sent thank-you keeps its date.
2. Open a collection that had cover picks: the same covers show.
3. Open a film set added from a TMDB collection: it counts the films you own.

**Model:** Opus. **Hours:** 0.25 (about 15:45 to 16:00). **OpenAI spend:** $0.
