# RDB4 coverage eval scripts

Reusable scripts behind `docs/RELEASE_DB_COVERAGE.md`. They cost nothing: no paid API, no key, no write to a shared
or cloud database. They hold no private data; the photos, the labels and the answers live in folders you pass in
(Ethan's are under the gitignored `exports/rdb4/`).

## What is here

| File | What it does |
|---|---|
| `decode.mjs` | Node: decodes retail barcodes from raw grey images with `zxing-wasm`, the decoder the app's scanner uses |
| `rdb4.py` | `decode` (photos to barcodes), `lookup` (barcodes to the free sources), `tmdbmatch` (TMDB IDs to Wikidata), `coverage` (counts from your judgments), `tokens` |
| `sizes.py` | Bytes per row in a throwaway schema of the **local** Supabase database (refuses a non-local URL) |

## Needs

- The repo's venv (`.venv`) with Pillow and `pillow-heif` (HEIC photos). `tiktoken` is optional (`tokens` only).
- Node 20 or later, and `zxing-wasm` (3.x), which `frontend/node_modules` already has.
- For `sizes.py`: `psycopg`, and the local stack up (`npx supabase start`). It never runs `db reset`, and drops its own
  schema, `rdb4_scratch`, when it ends.

## Run (PowerShell, from the repo root)

```powershell
# 1. Barcodes from a folder of item folders (each holding photos). Writes OUT\decoded.json.
.venv\Scripts\python scripts\rdb4_coverage\rdb4.py decode --photos demo-photos --out exports\rdb4 `
  --zxing frontend\node_modules\zxing-wasm

# 2. Write OUT\labels.json by hand from decoded.json: per folder {"kind": ..., "barcodes": [{"code", "kind", "how"}]}.
#    Add codes the decoder missed only when you read them off the photo and the check digit passes ("how": "hand-read").

# 3. Look every distinct barcode up once (answers cached in OUT\cache, so a re-run asks nothing twice).
.venv\Scripts\python scripts\rdb4_coverage\rdb4.py lookup --labels exports\rdb4\labels.json --out exports\rdb4 `
  --sources upcitemdb,openlibrary,opf
.venv\Scripts\python scripts\rdb4_coverage\rdb4.py lookup --labels exports\rdb4\labels.json --out exports\rdb4 `
  --sources wikidata          # Wikidata's search API (haswbstatement), one request per code
# add --music for MusicBrainz, only if the set has music with barcodes

# 4. How many TMDB IDs Wikidata knows (refs.txt: one tmdb_movie:ID or tmdb_tv:ID per line).
.venv\Scripts\python scripts\rdb4_coverage\rdb4.py tmdbmatch --refs refs.txt --out exports\rdb4

# 5. Bytes per row, local database only. films.json: [{"qid", "title", "tmdb", "year"}] from Wikidata (P4947).
.venv\Scripts\python scripts\rdb4_coverage\sizes.py --db postgresql://postgres:postgres@127.0.0.1:54322/postgres `
  --films films.json
```

Then judge each hit by hand (right release, right work but wrong edition, or wrong) against the item's photos; the
scripts only fetch. Write the verdicts to `results.json` (per folder: `kind`, `primary` code or null, `verdicts` per
source; the docstring of `coverage` gives the shape) and count them, offline:

```powershell
.venv\Scripts\python scripts\rdb4_coverage\rdb4.py coverage --results exports\rdb4\results.json
.venv\Scripts\python scripts\rdb4_coverage\rdb4.py coverage --results exports\rdb4\results.json --union openlibrary,wikidata
```

An item whose only code is printed (an ISBN on a copyright page, not a barcode) is out of the denominator: give it
`"primary": null` in the file you count, and report it beside the table, as the coverage doc does.

## Rules the scripts keep

- A generic User-Agent (`provenance-coverage-eval/0.1`), no name or email.
- UPCitemdb's free trial allows about 100 look-ups a day per IP and about 6 a minute: one every 12 seconds; after a
  429 it waits a minute and tries once more, and at a second 429 in a row the rest are recorded "not measured". Open Library and Open Products Facts: one a second. MusicBrainz: one every 1.1 s.
- Wikidata: the search API (`haswbstatement:P3962=...`), one request every 1.2 s, with every spelling of a code OR-ed
  in. The SPARQL query service answered 429 with a Retry-After of 1000 s after a few heavy queries and stayed shut for
  half an hour, so these scripts avoid it (one 1,000-row query was used, once, to fetch the film sample).
- Open Products Facts answers are measured only: nothing from them is kept beyond the private cache.
- A hit from UPCitemdb goes only to the private cache, never to a database; the scripts have no path to a database
  except `sizes.py`'s scratch schema.

## Test

`sizes.py` refuses any database that is not on this machine. Offline test, no network or database:

```powershell
.venv\Scripts\python -m pytest -q -p no:cacheprovider --rootdir scripts\rdb4_coverage scripts\rdb4_coverage
```
