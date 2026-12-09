# Demo import (D1)

Adds a collection to an existing account through the app's own API. It only adds: it never wipes, never touches a
password, and skips whatever the account already holds. How to run it, and what it never does, is in
[docs/DEMO.md](../../docs/DEMO.md#demo-account-d1).

| File | What it is |
|---|---|
| `import_demo.py` | The command. Signs in, plans, imports, reports. |
| `manifest.py` | The manifest's format and every check made before anything is written. |
| `planner.py` | What to add and what to skip (pure; tested with stubs). |
| `sample_collection.json`, `sample/images/` | A small made-up manifest and its tiny photos: the format by example, and what the offline test and a free local walk use. Committed. |
| `collection.json` | **Ethan's real manifest. Gitignored.** With `demo-photos/`, `demo-data/` and `.demo-user*.json` (also ignored): the repo is public. |

Tests: `backend/tests/test_demo_manifest.py` (offline). It runs the same checks on the sample, and on `collection.json`
when that file exists.

## The manifest (JSON)

```
schema_version   1
expected_email   the account's email; the run stops if the signed-in user is anyone else (checked before and after)
photos_dir       the folder the photo files are in, relative to the manifest file (or absolute)
people[]         key, name, relationship?
groups[]         key, name (1 to 60 characters), members (1 to 30 people's keys, in order)   (G1)
occasions[]      key, name, kind (holiday|birthday|wedding|sale|trip|purchase|inherited|other), occurred_on?, date_is_approximate?
items[]          things made by hand (below)
jobs[]           photos the AI read, in their final state (below)
```

Keys are short lowercase ids (`mug-blue`), unique across the whole file; items refer to occasions, people and groups
by key. A group already in the account (same name) is skipped and keeps the people it has.
Unknown fields are errors. There is no "demo detail" tag: only real details go in, and fields may stay empty.

**Item** (in `items[]`, or in a done job's `items[]`):
`key`, `name`, `category` (a path from `supabase/category_tree.json`, as `Video Games > Games`), and any of `source`,
`acquired_on`, `date_is_approximate`, `condition_grade` (new|like_new|very_good|good|fair|poor), `sealed`, `intent`,
`thank_you_sent`, `price_paid`, `location`, `notes`, `franchise`, `brand`, `signed_by`, `attributes` (keys are the
category's fields, inherited ones included; a pick-list value is one of its options; a number field takes a number),
`occasion` (a key), who gave it, `photos[]` (`file`, `sha256`; hand-made items only), and `release`.

Who gave it (G1): `giver`, one person's key, or `givers`, several: each a person's or a group's key (a group gives its
members, each with their own thank-you) or `{group, people}` for some of a group's people. One or the other, not
both. `thank_you_sent` marks every giver's thank-you sent (dated the day of the import).

**release** (what an item shares with everyone; leave it out for anything without a catalog fact):

- `barcode`: `{code, title, year?}`. The barcode is looked up through the app (the shared releases, then the catalog).
  `title` must be inside the title the catalog gives; `year` is checked only if the catalog states one.
- `work`: `{ref, title, year}` with `ref` as `tmdb_movie:129`, `tmdb_tv:246` or `ol_work:OL27482W`. The catalog must
  answer with this title and year, or the run stops. The manifest names the work; nothing is picked from a "strong"
  match.
- `works`: a box set's films instead of `work` (F5): `[{ref, title, year}, ...]`, 2 to 50, in the box's order, each
  checked like `work` (list the films, never a `tmdb_collection:` ref). A barcode release with no works yet gets them;
  one with other works stops the run.
- `title`, `format`, `edition`: for a release without a barcode (the title defaults to the item's name). An existing
  release of the same work (or the same set's works, in order) and the same title, format and edition (no barcode) is reused, so a rerun
  makes none twice; anything else near it goes to the duplicate check and stops the run as a question.
- `if_similar`: `stop` (default) or `decline`. A near-identical shared release is a question for Ethan, so the run
  stops; `decline` is the answer "mine is different", given in advance.

A barcode and a work together: the barcode's release is linked to the work if it has none.

**Job** (in `jobs[]`): `key`, `mode` (single|group), `state`, `photos[]` (each `file`, `sha256`), `occasion?`,
`barcode?`, and:

- `photos[]` are the photos the AI read together, in order, the first being the main one: 1 to 4 photos of one item
  in single mode (a stack, P1: front, back, spine, a detail), exactly one in group mode. The older single `photo`
  (`file`, `sha256`) still reads, as a stack of one; a job lists one or the other. Every photo counts toward the
  200-a-day intake cap.
- `state: done`: `card` (the recorded card) and `items[]`, what was confirmed, edits applied. Confirmed through the
  app's own confirm route; the first item gets every photo of the job (main first) and each other item a copy.
- `state: needs_review`: `card` only. It appears under Photos, waiting for review.
- `state: failed`: `error` only (the text shown). Never queued, so no worker picks one up.

`card` is what the worker stores: a single-item card (`app/ai.py` `card_model`) or a group scene (`Scene`), checked
against the worker's own schema as it is now. `prompt_version` (optional) is the intake prompt version that wrote it; a
different one is refused. The card's `category_id` is not in the manifest: the importer writes the target database's id
for the card's category path.

## What the importer decides

- Person or occasion: skipped if one with the same name (any case or spacing) is there.
- Item: skipped if the account holds an item with the same name in the same category (counted: two copies need two).
- An item already there with fewer photos than the manifest lists, or an imported job waiting with fewer photos than
  its `photos[]`, is a problem and the run does not start (a stopped run may have left it so; add the photos in the app or take it out of the
  manifest).
- Before any private row is written, every category path, catalog work and barcode is checked.
- Job: skipped if a job with its key is there (written into the job's `usage` as `import.key`); finished (confirmed) if
  it was left waiting while the manifest says done. A done job with only some of its items present is a problem, not a
  guess.
- Items are added oldest first (undated first), so "recently added" reads right.
- Limits: 200 intake photos a day per user, UPCitemdb's 20 lookups a day per user (the importer paces them 13 s apart).
