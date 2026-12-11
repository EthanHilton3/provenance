# Provenance: Final Report

CS 452 final project, December 2026. Repo: https://github.com/EthanHilton3/provenance

## Summary

Provenance is a phone-first web app for cataloging the exact things you own. You photograph an item (or scan its
barcode) and an AI proposes a card (what it is, which edition, format, condition) that you confirm or fix. The app
doesn't sort anything for you: it groups your things by the category, occasion and person you gave them, and you build
your own collections and choose which sets to track.

## Demo

Recorded at phone size with a demo account, the real AI and the real catalogs (about $0.03 of OpenAI). The AI's
reading time is sped up and labelled.

<table>
<tr>
<td width="50%" valign="top" align="center">
<img src="docs/images/demo/1-add-by-photo.gif" width="300" alt="Adding Metroid Dread by photo: stack front and back, upload, the card fills in, answer, save"><br>
<b>1. Add by photo</b><br>
<sub>Front and barcode stacked as one item. The barcode is read on the phone, the AI fills in the card, I answer and save.</sub>
</td>
<td width="50%" valign="top" align="center">
<img src="docs/images/demo/2-shelf-photo.gif" width="300" alt="A photo of a Zelda display becomes a list of cards; untick the background games; save five items"><br>
<b>2. A shelf in one photo</b><br>
<sub>GPT-6 Sol lists 13 things and where each one is. I untick the games on the shelf behind and save the other five.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top" align="center">
<img src="docs/images/demo/3-barcode-already-own.gif" width="300" alt="Typing a barcode finds the release and says You have this already"><br>
<b>3. A barcode I already own</b><br>
<sub>The release comes from the shared catalog at once, with no AI call, and the card says I already have it.</sub>
</td>
<td width="50%" valign="top" align="center">
<img src="docs/images/demo/4-organize.gif" width="300" alt="Items grouped by category, occasion and person; a new collection; a film set at 3 of 3"><br>
<b>4. Organizing</b><br>
<sub>Group by category, occasion or giver; make a collection; a set at 3 of 3, filled by one box set.</sub>
</td>
</tr>
</table>

Step-by-step demo scripts for each feature are in [docs/DEMO.md](docs/DEMO.md).

## Diagrams

### System design

![Tech stack: phone browser (Vue 3) to FastAPI backend to Supabase; the backend alone calls OpenAI, UPC lookup, TMDB, Open Library and IGDB](docs/images/tech-stack.png)

The browser signs in with Supabase Auth and sends its token to the FastAPI backend, which checks it on every request.
Only the backend holds API keys and calls OpenAI or a catalog.

| Layer | Choice |
|---|---|
| Frontend | Vue 3 + Vite + Tailwind, installable web app |
| Backend | FastAPI (Python), plus background worker processes |
| Database, files, sign-in | Supabase: Postgres with row-level security, pgvector and pg_trgm; private Storage; Auth |
| AI | OpenAI GPT-6 Luna (one item) and GPT-6 Sol (a shelf of items); text-embedding-3-small; BiRefNet run locally for photo cutouts |
| Catalogs | UPCitemdb (barcodes), TMDB (films and shows), Open Library (books), IGDB (games) |

### Two kinds of things

Everything in Provenance is an **item**: my copy of something, with its photos, condition, price paid, where it is,
and who gave it to me. Items are private. What differs is whether the thing is a product that other people own too.

- **Catalog things** (a video game, book, film, LEGO set, amiibo, toy). Thousands of people own the same product, so
  the app splits it into three levels:
  - a **work**, the title itself: *A New Hope*.
  - a **release**, one product you can buy: the 4K steelbook, with its barcode, format, edition and full price.
  - my **item**, my copy of that release: opened, bought in 2021, a birthday gift.

  Works and releases are the **shared catalog**: they're filled in once and reused by every user. An item points to
  one release, and a release lists the works it contains, so a trilogy box set is one release with three works.
- **One-of-a-kind things** (my grandma's heirloom, a painting, a family photo, a handmade quilt). Nobody else owns
  "this one," so there's no work or release to share. The item has no release (`release_id` is null) and is
  described only by its name, its category's fields and its photos. It never touches the shared catalog.

![Two kinds of things: the shared catalog holds a work (A New Hope) and its release (the 4K steelbook); my item and another user's item both point to that release; a one-of-a-kind item (grandma's heirloom quilt) has no release and never enters the shared catalog](docs/images/two-kinds-of-things.png)

This split is why the shared catalog matters:

- **Scanning a barcode** finds the release by index, so the card fills in at once with no AI call. The first person
  to add a product does the work for everyone after them.
- **Sets** ("8 of 13 films") count works, so the app knows I own a film even when it's inside a box set.
- **"Already own it?"** can say "you have Spirited Away on DVD; this is the Blu-ray," because both releases share
  one work.
- **Privacy has a clear boundary.** Shared rows hold only catalog facts. Anything personal (price paid, location,
  giver, condition, photos) lives on the private item.

### Database (ERD)

![ERD: shared catalog (sets, works, releases, categories, catalog_cache) and private RLS tables (items, photos, intake_jobs, occasions, people, collections, wishlist)](docs/images/erd.png)

The key idea is the split between **shared catalog data** (works and releases that every user can read, such as "Spirited
Away, 2017 Blu-ray, barcode 0786936...") and **private data** (my items, photos, prices, where they are, who gave them
to me), which only the owner can see. The full ERD, with every column, is in
[docs/DESIGN.md, "Data model (ERD)"](docs/DESIGN.md#data-model-erd).

### Photo intake, step by step

![From a photo to a saved item: 1 photograph it, 2 upload (GPS stripped), 3 a worker claims the job with SKIP LOCKED, 4 the AI proposes a card, 5 match the catalog, 6 the owner checks the card, 7 saved; a known barcode skips steps 2 to 5 with no AI call](docs/images/photo-intake.png)

<sub>Diagram source: [docs/images/diagrams-source.html](docs/images/diagrams-source.html).</sub>

What those steps look like in the app:

| 1. The card | 2. A shelf | 3. A box set |
|---|---|---|
| ![The card for Metroid Dread: found by the barcode read off the photo, nothing linked until "Use it", and one question](docs/images/demo/step-1-card.jpg) | ![A shelf photo: 11 items found, each with what the AI read and where it is, and marks for what to check](docs/images/demo/step-2-shelf.jpg) | ![The Dark Knight box set: films read off the box; for "The Dark Knight" the app asks which film instead of guessing](docs/images/demo/step-3-box-set.jpg) |
| The barcode on the back was read on the phone and found the release. Nothing is linked until I tap **Use it**. | Sol lists every item with what it read and where it sits. Anything it's unsure of is marked **Check**. | The films printed on the box are matched to TMDB. Where the name is ambiguous, the app asks instead of choosing. |

| 4. Already own it? | 5. A set |
|---|---|
| ![Scanning a barcode I already own: "You have this already", with Save another copy or Open the one I have](docs/images/demo/step-4-already-own.jpg) | ![The Dark Knight Collection set: 3 have, 0 still need, 100%, filled by one box set](docs/images/demo/step-5-set.jpg) |
| Before saving, the app checks my own items. It's a question, never a block: a second copy is allowed. | A set counts **works**, so one box set release fills all three films. |

## What I learned

1. **A Postgres table makes a good job queue.** Bulk photo intake doesn't need Redis or a queue service: each photo is
   a row in `intake_jobs`, and workers claim rows with `SELECT ... FOR UPDATE SKIP LOCKED`, so two workers never
   process the same photo. I load-tested it ([docs/LOAD_TEST.md](docs/LOAD_TEST.md)): 100 photos with 2 workers took
   about 4.4 seconds, each worker claimed exactly 50, and every result was written once. Four workers took 3.1 seconds.
2. **Security belongs in the database, not the app code.** Row-level security enforces the private/shared line, so even
   a bug in an API route can't leak someone's items, prices or photos. Storage paths are prefixed by user id and read
   through short-lived signed URLs, and photos have their GPS data stripped on upload. A shared collection link shows
   only the fields its owner chose, and never prices or locations.
3. **Measure the AI before you trust it, and expect the trouble after it answers.** Before building, I ran feasibility
   tests on 26 of my own items with my own answer key, comparing four model setups. After building, an evaluation
   harness ran the same photos through the real app ([docs/EVALUATION.md](docs/EVALUATION.md)): 26 of 26 became saved
   items, with the category right on all 26. The worst problems weren't wrong guesses. They came after the model
   answered: free text landing in pick-list fields, and made-up titles getting into the shared catalog. Fixing those
   meant cleaning and checking the AI's output, not changing models. Likewise the duplicate-release threshold
   (cosine distance 0.028) was picked from 42 labelled pairs ([docs/DUPLICATE_THRESHOLD.md](docs/DUPLICATE_THRESHOLD.md)),
   not guessed.
4. **Coding agents need a written process.** When AI agents write most of the code, the main job becomes keeping
   them on track. What made that work was the
   rules file ([CLAUDE.md](CLAUDE.md)), a status page ([PROGRESS.md](PROGRESS.md)), a written record of each session
   ([progress/](progress/)), and tests plus an independent review before anything counted as done.
5. **Lock the look before building screens.** I tried three very different visual directions as mockups on my own
   photos, went through six rounds of comments, and then wrote one spec ([docs/VISUAL_DIRECTION.md](docs/VISUAL_DIRECTION.md)).
   After that, UI sessions built to the spec instead of reinventing buttons and layouts each time.

## Does the project integrate with AI?

Yes. In every case the AI only proposes: **the model never writes to the database.** The owner confirms or edits each
card before anything is saved, and words printed on a photographed box are treated as data, never as instructions.

- **One item (GPT-6 Luna).** One to four photos of the same thing (say, the front and back of a game) go to OpenAI
  GPT-6 Luna at low reasoning effort and 768 px. It returns a JSON card checked against a schema: category, name,
  edition, format, category-specific fields, a clean title for catalog search, and one follow-up question (for example
  "Is it still sealed?"). It costs about **$0.21 per 1,000 photos** with prompt caching.
- **Many items in one photo (GPT-6 Sol).** A photo of a whole shelf or display goes to the larger GPT-6 Sol at
  2048 px, which lists every distinct item with what it read on it, where it is in the photo, and how sure it is. Each
  one becomes a card on a single grid, so a shelf is confirmed in one pass, and items it can see but can't name show as
  "unidentified." I chose Sol over Luna here because in my feasibility test Luna invented items on crowded shelves
  and Sol didn't. Sol costs about 20 times more per token, so it's used only for these photos.
- **Box sets (read by Luna as one item).** A box set is one item, so it goes through the one-item path. Luna lists
  what's printed on the box ("The Fellowship of the Ring, The Two Towers, The Return of the King"). The app finds the
  TMDB collection and ticks only the films named on the box, and the user can untick any of them.
- **Duplicate releases.** New releases are embedded with text-embedding-3-small (512 dimensions, stored in pgvector).
  When a new one is close to an existing release, the app asks the user whether it's the same one. It never merges
  them on its own.
- **Photo cutouts.** An open-source background-removal model (BiRefNet, run locally through rembg, so it's free) cuts
  an item out of its photo for the tile views. It runs only when the owner asks for it.

Barcodes are read on the phone with zxing-cpp compiled to WebAssembly, with no AI and no network, so a known barcode
skips the AI call entirely.

## How I used AI to build the project

Almost all of the code was written by Claude Code, with me deciding what to build, how it
should look and behave, and whether it was done.

- **Planning with AI, then building from the plan.** Each feature started as a written plan item (in
  [docs/DESIGN.md](docs/DESIGN.md), "Build plan and daily goals") with its scope and the tests that would prove it
  worked. I used the stronger model (Opus) for planning, database migrations, row-level security and hard bugs, and a
  faster model (Sonnet) for building from a written plan.
- **Batch runs.** Later in the project, groups of three to five features ran unattended. For each part, one AI agent
  built the feature on its own git branch, then a fresh agent reviewed it, and every real finding was fixed with a test
  before the next part started. Each batch had a spending cap (most ran at $0 on fake models), and pushes, merges and
  cloud database changes always waited for my yes.
- **Rules the agents read every session.** [CLAUDE.md](CLAUDE.md) holds the working rules: never edit an existing
  migration, the model never writes to the database, fakes before paid AI runs, a dry run before any cloud push, no
  secrets or personal data in this public repo, and a "definition of done" (all three test suites pass, a walk through
  the screens in a browser, a code review, and a session record).
- **Design mockups.** I had Claude make side-by-side mockups on my own item photos, commented on them over several
  rounds, and only then locked the look in a spec.
- **AI to judge AI.** In the evaluation, a model graded each intake card against my answer key. I spot-checked its
  grades and measured how much they varied between runs (about plus or minus 15 points at 26 items) before trusting
  any comparison.

Over the project there were 74 pull requests, 34 database migrations, and about 2,000 automated tests (476 database,
929 backend, 655 frontend at the last full run). The evaluations cost $0.44 of OpenAI in total.

## Why this project interests me

One of my great joys in life is collecting items in my various nerd interests: mainly books, movies and video games. And I often spend time browsing online shops for other nerd things to add to my collection. The only thing is, with so much stuff, I can hardly remember all I have. That's why I wanted to create a user-friendly and visually stunning service that allows people to keep track of the items that are most precious to them, and to organize them as they see fit, so at a moment's notice they can see what they own, and show it off too.

Hence, Provenance. Now I can see all the books in my Brandon Sanderson Cosmere book collection (and all the ones I'm missing), all of the manga box sets I own (and the few I still want), all of the individual manga volumes I have (and the gaps in those series), all the popcorn collector tins I've gotten from the movies over the years, all of the video games and consoles and accessories and add-ons I have, not to mention my pin collection and board game shelf, all in a single database.

And the fact that AI can make the intake process so much easier with photo analysis and ingestion, of single items or a whole shelf, just blows my mind. Typing out all of my collections by hand is why I've never kept such a list, so the interesting problem of my project was whether AI could do most of the typing for me without putting wrong facts into my records.

And I'm only getting started. Next I want to add wishlists, so the gaps in my collections turn into a list of what to look for. I also want joint ownership, so two people can share an item, like a board game my roommate and I bought together. And lending and borrowing, so I know which of my books a friend has and who I've borrowed from. I want to be able to give an item away for good, so it moves to the new owner's collection instead of just disappearing from mine. And I want to keep a history of every item, where it came from and who has owned or held it, which is what the name Provenance is all about.

## Failover, scaling, performance, authentication and concurrency

**Authentication and authorization.** Supabase Auth handles sign-in, and the backend checks the user's token on every
request. Postgres row-level security keeps items, photos, prices, locations, collections, occasions and people visible
to their owner only. Shared works and releases are readable by every signed-in user but written only by the backend,
and new ones start unverified. Photos live in a private bucket under the owner's id and are read through short-lived
signed URLs. API keys exist only on the server. AI intake is rate-limited per user (200 photos a day), as are barcode
lookups.

**Concurrency.**
- *Job queue:* workers claim intake jobs with `FOR UPDATE SKIP LOCKED`, so no photo is processed twice. A worker's write
  is tied to its own claim, so a job's result is written once (load-tested with 1, 2 and 4 workers).
- *Two people adding the same new barcode at once:* a unique index on `barcode` plus `INSERT ... ON CONFLICT`.
- *Editing the same item from two devices:* each item has a `version` column (optimistic locking). A stale save is
  rejected, and the app shows a "changed since you loaded it" panel where you choose whose change to keep.
- *Two tabs saving the same thing:* the "Already own it?" check warns, but never blocks a deliberate second copy.

**Scaling and performance.** Lists use indexes on `(owner_id, category_id)`, a GIN index on the category fields,
`pg_trgm` for name search, and keyset pagination ("load more") instead of offsets, so they stay fast past 1,000 items.
Photos are resized to one JPEG of at most 2048 px on upload. Catalog responses are cached in a `catalog_cache` table
with a time limit, so free API tiers (about 100 UPC lookups a day) last, and a known barcode skips the AI. Workers are
separate processes, so scaling intake means running more of them against the same queue. At 1,000 users adding 50
items a month, I estimate about $15 to $25 a month for AI and about $25 for Supabase Pro.

**Failover.** If OpenAI or a catalog is down, typing an item in by hand still works. An intake job that fails is
retried with backoff (30 seconds, then 60, and so on) up to a set number of attempts. Each claim is a lease: if a worker
dies mid-job, the job goes back to the queue, or is marked failed with its reason after the last attempt. A catalog
that doesn't answer isn't recorded as "not found", so a later attempt asks again. Catalog calls have timeouts and fall
back from one search to the next (ISBN, then title, then title without edition words). Cutouts work the same way
(leases, retries, a "Try again" button) and leave the original photo if they fail. Supabase provides managed Postgres
backups.

**What isn't done yet:** the app isn't deployed to a public host. It runs locally against the cloud Supabase project,
and I've tested it on my phone through a Cloudflare tunnel. A data export (CSV or JSON) is planned but not built.

## Links

- Class channel post: [Provenance in Report - Final Project](https://teams.microsoft.com/l/message/19:300a7be927c641e594f055f5a835fbe8@thread.tacv2/1796968463062?tenantId=c6fc6e9b-51fb-48a8-b779-9ee564b40413&groupId=b86c5bcb-e75f-451a-ae35-ed8e1c660524&parentMessageId=1796968463062&teamName=CS%20452%20(Fall%202026)%20002&channelName=Report%20-%20Final%20Project&createdTime=1796968463062)
- Sharing as an example for future students: yes, share
- Design and build plan: [docs/DESIGN.md](docs/DESIGN.md)
- Hours log (about 65 hours): [PROJECT_LOG.md](PROJECT_LOG.md)
