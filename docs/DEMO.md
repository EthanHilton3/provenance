Status: Current.

# Core demo script (S8 milestone)

About five minutes: add, browse, edit, photos. Written from a real run of the app against local Supabase.

## Before the demo

1. Docker Desktop running, then `npx supabase start` in the repo root (or use the cloud project, see the README).
2. Backend: `cd backend && ../.venv/Scripts/python -m uvicorn app.main:app --port 8001` (the port in `frontend/.env.local`).
3. Frontend: `cd frontend && npm run dev`, then open http://localhost:5174 (on a phone: the same page through the computer's address).
4. Have three photos ready (an item, an album cover, a mug). Use a fresh email so the list starts empty.

## Steps

1. **Sign up.** Open the app signed out: it lands on the front page. Log in, then Create account on the log-in page, with an email and a password of 8+ characters (see the front-door demo below). You land on an empty "Nothing catalogued yet" screen with an Add button.
2. **Add a game.** Name it "Zelda: Tears of the Kingdom". In Category type `video game` and pick Video Games › Games. The form now shows Region (inherited from the parent Video Games), Platform, Edition and Completeness (the category's own). Set Platform to Switch, add a photo, Save. *Point out: the picker searches names and descriptions, and the fields change with the category.*
3. **Add an album.** Name it "Rumours", category `album` → Music › Albums. Set Format to Vinyl and Record size, Speed and Pressing appear; switch Format to CD and they disappear (and come back with their values if you switch back). Add a photo, Save.
4. **Add a mug.** Name "Blue diner mug", category `mug` → Kitchen › Drinkware (Material, Pieces). Open "More details" and set Brand to Pyrex. Add a photo, Save. *Point out: franchise, brand and signed by are on every item, whatever the category.*
5. **Browse.** Back on Items, the three items are grouped by category with thumbnails. Fold a group by tapping its header (it is remembered on this device).
6. **Open and edit.** Open the game: read-only rows for its fields, then Edit, change Platform to Switch 2 and Condition to Like new, Save. The "Saved." banner shows and the list now carries "Like new".
7. **Change a photo.** On the game, Choose photos to add a second, tap the first, Delete photo, confirm. One photo remains and becomes the thumbnail.
8. **Category change keeps your data.** Edit the album, change its category to Kitchen › Drinkware. Artist and Format are kept under "Other details" instead of being thrown away. Cancel (or Save if you mean it).
9. **Delete.** Open the mug, Delete, and read the confirmation ("the item and its 1 photo will be gone for good"). Confirm; the list now has two items in two categories.
10. **Two devices (optional, strongest moment).** Open the same item in two tabs, save an edit in one, then save in the other: the "changed since you loaded it" panel shows what changed and lets you use theirs or save yours on top.

## Known rough edges

Said out loud if asked; none of these block the flow.

- **Whole-number fields take decimals.** Pieces accepts 12.5, and so do Year and Edition number. The field library has no integer flag. Fixing it means a schema change (`category_tree.json`, the migration and the DB tests).
- **No date, unit or "required" field types.** The library has text, number, yes/no and choice. Dates are only the item's own "Acquired" field.
- **The backend checks that a field value is one plain value but not that its key belongs to the category.** That is deliberate (an old category's values must survive), so a wrong-category key is kept, not rejected.
- **Category fields from a previous category show as "Other details"**, with a label made from the key ("Piece count"), not the original label ("Pieces").
- **No filter on Items beyond sort** (S14b added search and the grouping switch), and no "all Video Games" roll-up: groups are the leaf categories only. The API can already filter by category.
- **The first photo is the thumbnail**; there is no reorder or "make cover".
- **Deleting is permanent** (no trash). On the hosted project a photo you already viewed can keep loading for a short while after deleting it (CDN cache; see the README).
- **No barcode scan, collections or occasion views yet** (S11 onward). AI intake from photos is below (S10).
- **Not covered by this run:** the phone camera button, HEIC photos from a real phone, and the layout at phone width. The walk used a desktop browser and generated JPEGs through the file picker. The phone was checked in S7, before the category redesign.

# AI intake demo (S10)

About five minutes: a batch of single photos, one shelf photo, the follow-up questions, and saving twice from two tabs. Written from a run against local Supabase with the fake model, so it costs nothing and is repeatable.

## Before the demo

1. Local Supabase running (`npx supabase start`) with every migration applied (`npx supabase migration up`).
2. Point everything at the local stack, not the cloud project in `.env`: export `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` from `npx supabase status -o env` (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY`), the same two as `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`, and `API_TARGET=http://127.0.0.1:8001`. Environment variables win over the `.env` files.
3. Backend: `cd backend && ../.venv/Scripts/python -m uvicorn app.main:app --port 8001`.
4. Worker, fake model: `cd backend && ../.venv/Scripts/python -m app.worker --fake`. It refuses to start unless Supabase is local. For the real model, leave out `--fake` (it needs `OPENAI_API_KEY`; about $0.0003 a single photo with Luna, about $0.03 a shelf with Sol).
5. Frontend: `cd frontend && npm run dev`, open http://localhost:5174.
6. Photos. The fake model answers by the photo's main colour: **red** = a Switch game (sure), **green** = a film on disc (unsure, asks "4K UHD or Blu-ray?"), **blue** = a mug (low confidence), **nearly black** = the AI fails (3 tries, about 90 seconds). In "Many items" mode any photo gives the same seven-item shelf. Any plain coloured JPEG, PNG or HEIC works.

## Steps

1. **Batch.** Items › + › Choose photos. Choose a red, a green, a blue and a black photo. Keep "One item". In "All from an occasion" pick "+ New occasion…", type Christmas 2025, Add occasion. Upload and read 4 photos. *Point out: one job per photo; the list checks for progress on its own and stops checking once nothing is waiting.*
2. **The sure card.** Review the game. The photo sits beside the form; Platform is already Switch, Region US. Tap "Complete in box" in the question box. Sealed shows Opened with "AI guess": sealed is never shown as certain. The occasion is Christmas 2025. Save item: the next card opens.
3. **The unsure card.** On the mug, the name is marked "The AI was not sure what this is", and the AI's own question is shown as written. Change the name: the mark goes away.
4. **Two tabs.** Open the same mug card in a second tab, Save there, then Save in the first: "Already saved" with a link to the one item. Nothing is duplicated.
5. **Follow-ups and leaving.** On the film, the AI asks "4K UHD or Blu-ray?" and under it are one-tap Sealed and Format answers. Tap Opened and Blu-ray, go back to Photos, open the card again: the answers are still there (kept on this device until you save or discard). Save.
6. **Failed photo.** The black photo ends "Gave up after 3 tries" with Try again, Add by hand and Discard. Add by hand opens a blank card with the photo; name it, pick a category, Save.
7. **Shelf.** Switch to "Many items", upload one photo, Review. Seven rows, each with a category from what kind of thing it is (manga → Books › Manga, game → Video Games › Games…), "Check volumes", "Check edition" and "Check title" marks, and one-tap Sealed answers. "The AI also saw 2 things it couldn't identify".
   - The box set row says "Pick a category" and is left out until you choose one: tap it, search `video game`, pick Games.
   - Untick the amiibo. Open Trigun: Volumes says "vols 1 and 2"; correct it. Add an item the AI missed: a cologne bottle in Other.
   - Save the selected items. Each item gets its own copy of the shelf photo.
8. **Discard.** Upload another shelf, Review, Discard: the photo is deleted and the list moves on.

## Group-photo kind → category

| The model's kind | Category (changeable per row) |
| --- | --- |
| novel or book, art book or guide | Books (general) |
| manga or comic volume | Books › Manga |
| video game | Video Games › Games |
| movie or TV disc set | Movies & TV › Discs |
| amiibo or figure | Toys › Figures |
| trading card or card product | Games & Puzzles › Trading card games |
| board game or puzzle | Games & Puzzles › Board games |
| toy or building set | Toys (general) |
| wall art or decor | Home Decor (general) |
| electronics or accessory | Electronics (general) |
| kitchen appliance | Kitchen › Appliances |
| kitchenware | Kitchen (general) |
| furniture | Furniture (general) |
| box set or slipcase set | none: you choose |
| other | Other |

## Known rough edges (S10)

- **A run of volumes stays one item.** "vols 1-3" is kept as text in a Volumes detail beside the number field Volume; splitting a run into one item per volume is not built.
- **Photos uploaded together appear in any order** in the waiting list: a batch's jobs share one creation time.
- **After a tap, the next question moves under your finger**, so a fast double tap can answer two questions.
- **Photos that never became jobs** (the job request failed and you left before Try again) stays stored with no item and no job; nothing shows or deletes it yet.
- **Single photos can't go to a general category** such as "Books (general)" for a novel: the S9 single-item prompt offers leaf categories only. Group rows can.
- **Not covered by the S10 walk:** a real phone (the 390 px layout was checked in a desktop browser), the camera button, a real iPhone HEIC (a HEIC generated by pillow-heif uploaded and converted fine), light mode, and the real model.

# Barcode demo (S11)

About four minutes: a scan that finds the release with no AI call, a miss handed to the AI or to the form, and what happens when the catalog says no. Written from a run against local Supabase and the fake catalog, so it costs nothing and never spends the real UPCitemdb lookups (about 100 a day for the whole app).

## Before the demo

1. Local Supabase with every migration applied, environment pointed at it, as in the S10 demo above.
2. Fake catalog: `cd backend && ../.venv/Scripts/python -m uvicorn app.fake_upc:app --port 8002`. It answers with the products the barcode test found. Point the backend at it with `UPCITEMDB_URL=http://127.0.0.1:8002/prod/trial/lookup` (leave it unset for the real UPCitemdb).
3. Backend (port 8001) and frontend as before. For the AI path, run the fake worker too.
4. **Phone camera:** the camera needs https. In `frontend`, run Vite with `TUNNEL=1` set, then `cloudflared tunnel --url http://localhost:5174` and open the `https://….trycloudflare.com` address it prints on the phone. While it runs, anyone with that address can reach the dev app; stop it (Ctrl+C) when done. Without the tunnel the phone can still type the number and pick a photo, but not use the live camera.

## Barcodes to type (from the barcode test)

| Type this | What happens |
| --- | --- |
| `883929704736` | Lord of the Rings 4K: found; Format 4K UHD (marked "from the store listing"); edition answers "Extended & Theatrical" or Standard |
| `826663208511` | Nausicaa steelbook: found; Blu-ray; edition answer "Limited Edition Steelbook" |
| `045496960070` | Smash Bros Melee: found as a game; Platform GameCube |
| `045496906788` | Ocarina of Time: found as a game; Platform Switch 2; no edition words, so only Standard |
| `045496884796` | Switch 2 controller: not in the catalog |
| `045496600397` | IMG_9427 as the model misread it: refused by the check digit, nothing is looked up |
| `200000004293` | fake catalog only: a 429; every lookup then pauses for 30 s |
| `200000008888` | fake catalog only: no answer; the backend gives up after 8 s |

## Steps

1. **Scan.** Items › Scan a barcode. Tap Scan with camera (on the phone) and hold the Lord of the Rings box in the frame, or type `883929704736` and Look up. The card appears straight away: "Found by barcode and added to the shared catalog". *Point out: no AI call; the first person to scan a barcode adds it to the shared catalog for everyone.*
2. **The edition is a question, not a guess.** Tap "Extended & Theatrical" and Opened. Format is already 4K UHD, marked to check. Save item: "Saved … Scan the next one."
3. **Second scan is free.** Type `0883929704736` (the EAN-13 spelling of the same box). "Found by barcode in the shared catalog": answered from `releases`, no outside call, the same release.
4. **Misread.** Type `045496600397`: "Those digits don't pass the barcode's check digit". *Point out: this is the misread the barcode test caught.*
5. **Miss, by hand.** Type `045496884796`: "This barcode isn't in the catalog yet", with Photograph the box and Add by hand. Add by hand: "Barcode 045496884796 is saved with this item"; name it, pick Video Games › Controllers, Save. The item shows Barcode under Other details.
6. **Miss, by photo.** Scan the controller again (answered from the cache this time), Photograph the box. The intake page says the barcode is kept with one photo; Many items is locked and choosing two photos is refused. Upload one, review the AI's card: the barcode is on it.
7. **Pick a photo.** Pick a photo of the barcode instead of the camera. A photo with no barcode in it says so and suggests a closer one.
8. **When the catalog says no.** Type `200000004293`: "The barcode catalog is busy". Type any other new code within 30 s: "The catalog asked us to slow down". Nothing is cached, so the same codes are asked again later.

## How it decides (for questions)

- Lookup order: `releases` by barcode → `catalog_cache` (hits 30 days, misses 7) → UPCitemdb. A 429, timeout or server error is never cached.
- Budget, shared by everyone (`catalog_calls`, `begin_catalog_call()`): 90 lookups in 24 h for the app (10 of the 100 left for testing by hand), 20 per user, 5 a minute, and a pause for as long as a 429 asks.
- Releases are written only by the backend (`release_from_catalog()`, `INSERT … ON CONFLICT DO NOTHING`): two people scanning at once get one release, and a later answer never changes it. Edition and format stay empty on the release; your answers go on your item.

## Known rough edges

- **The barcode on an item is stored as EAN-13** (`0883929704736`), one more digit than the UPC-A printed on most boxes. The scan page shows the printed form.
- **A miss doesn't make a shared release yet.** The barcode stays on your item (or the intake job) until S12's user-created releases.
- **Two people scanning the same new code at the same moment can spend two lookups.** They still get one release.
- **No release view on the item page** yet; the link is there (`items.release_id`) but nothing shows it.
- **Not covered by the S11 walk:** a real phone camera (the live scan was driven by a drawn barcode fed in as a fake camera stream, through the same WASM decoder iPhone uses), iPhone Safari itself, the tunnel, the phone-width layout of the card, real photos from the barcode test (generated photos only), and the real UPCitemdb (`PROVENANCE_LIVE_UPC=1 pytest tests/test_live_barcode.py -s`, one lookup, not run).

# Catalog match and shared releases demo (S12)

About five minutes: a photo card that finds its film, saving it to the shared catalog, the "this looks like an existing release" question, a barcode release getting its film, and what happens when the catalog says no. Written from a run against local Supabase with the fake model, a fake TMDB and Open Library, and fake embeddings, so it costs nothing and calls nobody.

## Before the demo

1. Local Supabase with every migration applied, environment pointed at it, as in the S10 demo.
2. Fake catalogs: `cd backend && ../.venv/Scripts/python -m uvicorn app.fake_catalog:app --port 8003` (TMDB and Open Library in one) and the fake UPCitemdb from S11. Point the backend at them: `TMDB_URL=http://127.0.0.1:8003/3`, `OPENLIBRARY_URL=http://127.0.0.1:8003/ol`, `UPCITEMDB_URL=http://127.0.0.1:8002/prod/trial/lookup`.
3. `EMBEDDINGS_FAKE=true` for the backend: word-overlap vectors instead of OpenAI. The backend refuses it unless Supabase is local. For the real duplicate check leave it unset (it needs `OPENAI_API_KEY`; about $0.0000004 a release).
4. Backend, fake worker and frontend as before. Photos: **green** = a film on disc (Spirited Away), **red** = a Switch game.

## Steps

1. **The match.** Items › + › Choose photos, one green photo; Review. Under the form: "Which film is this?" with **Spirited Away (2001)**, its Japanese title, TMDB, and **Best match**, already chosen. *Point out: the AI's search text was cleaned in code; the year in it is a hint, not part of the title.*
2. **Share it.** "Add this release to the shared catalog" is ticked, and the line under it says what is shared (title, format, edition, barcode; the film's title, year and kind) and what stays private. Tap Opened and Blu-ray, type a note ("Gift from grandma"), Save. The item is linked to a new shared release, linked to the TMDB film. The note is only on your item.
3. **Use it?** Upload another green photo. Set Packaging to Standard case, Blu-ray, Save: "This looks like a release that's already in the shared catalog. Use it?" with Spirited Away · Blu-ray · Standard edition · 2001. Use this one: the item links to that release; nothing new is made.
4. **Not a duplicate.** A third green photo, left as Steelbook, Blu-ray, Save: no question, because a steelbook is a different release. It gets its own release under the same film.
5. **No, mine is different.** Two red photos (Zelda, a game: no catalog search, just the shared-catalog box). Save the first. Save the second: the question appears; No, mine is different makes a second release, and both share one game work. *Point out: you decide; nothing is merged for you.*
6. **A barcode release gets its film.** Scan a barcode, type `826663208511` (Nausicaä steelbook). The store's long title still finds **Nausicaä of the Valley of the Wind (1984)** as Best match (the search drops "(Limited Edition Steelbook) (Blu-ray + DVD)"). Save: the release is linked. Type the code again: "In the shared catalog as Nausicaä of the Valley of the Wind (1984)", and no search.
7. **A weak match is never chosen for you.** Type `032429348128` (Star Trek: Stardate Collection). The only result is Star Wars (1977), listed but not chosen: "Nothing is linked until you choose."
8. **The catalog says no.** In "Search for", type `Star Trek ratelimit` and Search: "The catalog can't be reached right now; you can still save." Save works. Every TMDB search pauses for 30 s after that 429, and nothing was cached.
9. **Credits.** About (top right): the TMDB logo and notice, Open Library and UPCitemdb.

## How it decides (for questions)

- **Catalogs:** Movies & TV → TMDB (film, show, or both when the card doesn't say), Books → Open Library, Video Games › Games → no catalog (no IGDB yet) but can be shared, everything else → no catalog and no sharing.
- **Fallbacks:** ISBN (books) → the title with the year hint → the title with format, platform, edition words and brackets removed, no year → nothing ("None of these" makes a user work).
- **Strong or weak:** strong only for an exact title the year confirms, or the only exact title when there is no year. TMDB has two shows called "Avatar: The Last Airbender" (2005 and 2024): without a year that is weak, so nothing is chosen.
- **Cache and limits:** `catalog_cache` keeps results 30 days and empty answers 7; 429s, timeouts and errors are never cached. TMDB 6 s timeout, Open Library 10 s (it took 5.3 s in the smoke test), one retry after a short backoff. Per-user and per-minute caps through `begin_catalog_call()`, and a pause as long as a 429 asks.
- **Duplicate check:** releases without a barcode embed "title | format | edition | year" with text-embedding-3-small at 512 dimensions. An existing release is offered when the cosine distance is at most 0.028 and the formats don't differ ([evidence](DUPLICATE_THRESHOLD.md): 14 of 18 duplicates found, 0 of 24 different editions or formats offered). A barcode decides by its unique index instead.
- **Two people at once:** creating a release takes an advisory lock and re-runs the check inside it, so the second person is asked "use it?" about the first's release instead of making a twin. One work per catalog entry (unique `catalog_ref`, ON CONFLICT), and a release keeps the first work it was linked to.
- **Privacy:** the API accepts only catalog facts for a shared release. `created_by` on releases and works is hidden from users by column grants, so nobody can list what another user has added.

## Known rough edges

- **The group-photo grid doesn't match or share yet.** Its rows save as before (decided for S12).
- **Some real duplicates are missed:** a diacritic (Nausicaä), a shortened title, "steel book" spelled apart, a missing year. A miss makes a second shared release; there is no merge tool for moderation yet.
- **UPCitemdb releases have no embedding**, so a photographed box isn't matched against a release someone made by scanning.
- **An ISBN that UPCitemdb doesn't know** goes to the photo or the form; Open Library isn't asked to make the release.
- **The barcode card's "Search for" box shows the store's full title**; the search itself drops the edition and format words.
- **If saving the item fails after the release was made**, the shared release stays (it holds catalog facts only).
- **User-made works are merged only by exact title, kind and year.**
- **TMDB's terms need a separate agreement for commercial use**, which the Pro plan would be.
- **Not covered by the S12 walk:** a real phone and the phone-width layout, the real vision model, the real TMDB, Open Library and OpenAI in the browser (each was called directly from the backend code in a smoke test instead: Princess Mononoke strong, the two Avatars weak, The Hobbit by ISBN, one real embedding through PostgREST into pgvector), light mode, and the cloud project (the migration is applied locally only).

# Pick-list values demo (F1)

About two minutes, on top of the S12 setup (local Supabase, fake model and catalogs, no cost).

## Steps

1. **Wordy platform.** A red photo: the fake model writes "Nintendo Switch game card", and Platform reads Switch.
2. **Words that fit no choice.** A green photo: Format is empty and marked with the model's words ("4K UHD or Blu-ray; not visible"), Packaging is Steelbook, and the words are under Other details. Tap Blu-ray and save: the shared release is Blu-ray, Steelbook, and the words are not kept on the item.
3. **Kitchen things on a shelf.** Any photo with "Many items": the toaster row is under Kitchen › Appliances.

## Known rough edges

- ~~**A disc with two formats can't be marked as both**~~ (fixed in F6, below).
- **A building set's number has no fake card**; it is covered by unit tests.
- **Not covered:** the real model with the new prompt (F3), a real phone, light mode, the cloud.

# Cleaned shared titles demo (F2)

About two minutes, on top of the S12 setup (local Supabase, fake model and catalogs, no cost).

## Steps

1. **A game.** A red photo: the fake model's search text ends in "Nintendo Switch". Under the share box the card says "Shared as a new title: The Legend of Zelda: Tears of the Kingdom". *Point out: change the name and the line follows.*
2. **None of these.** A green photo: with the film preselected there is no such line. Pick None of these: it appears. Type "Spirited Away 2-Movie Collection Blu-ray GKIDS" in "Search for", Search, None of these: still "Spirited Away".

## Known rough edges

- **Only the work's title is cleaned;** the release keeps the item's name.
- **Left on a game title on purpose:** bare "Wii", "Wii U", "Switch", "Genesis", "Saturn", "PC", because game names end in them.
- **Words the lists don't have stay;** the line shows the title before you save.
- **Not covered:** the real model's search text, real catalogs, a real phone, light mode, the cloud.

# Two formats on one disc demo (F6)

About a minute, on top of the S12 setup (local Supabase, fake model and catalogs, no cost). Needs
`npx supabase db reset` (or the F6 migration) on the local database.

## Steps

1. **The question.** A green photo: Format is empty (the fake model can't tell 4K from Blu-ray), and "Format?" offers
   seven: 4K UHD, **4K UHD + Blu-ray**, Blu-ray, **Blu-ray + DVD**, DVD, HD DVD, Other.
2. **Save a combo.** Tap 4K UHD + Blu-ray, Opened, and save with the shared-catalog box ticked: the shared release's
   format is 4K UHD + Blu-ray.
3. **Not the plain disc.** Another green photo, Blu-ray, Steelbook: no "already in the shared catalog" question; a combo
   pack and the plain Blu-ray are different releases.

## Known rough edges

- **The model is asked for a combo only when the case shows both** (prompt v3, not yet measured: F3). "4K UHD / Blu-ray"
  or "4K or Blu-ray" from the model still asks.
- **No option for three formats in one case;** three named on a card or in a listing give 4K UHD + Blu-ray.
- **Releases shared before F6 from combo text are "4K UHD" or "Blu-ray",** so saving the same disc now as a combo makes
  a twin release. D2 should look before the cloud import.
- **A player's store listing** ("… Blu-ray Disc DVD Player") is read as Blu-ray + DVD and a film; it is only a hint.
- **After the cloud push, restart a running worker:** it loads the categories at startup.
- **Not covered:** a browser walk at phone width, a real barcode listing, the real model, the cloud (migration not pushed).

# Demo account (D1)

How Ethan's own collection gets into the app for the demo. D1 built the tool; the import comes later (D1's local
import, then D2 on the cloud). The tool adds to an existing account through the app's own API and never wipes it. Format,
safety checks and what it decides are in [scripts/demo/README.md](../scripts/demo/README.md).

## What it never does

- Never wipes or deletes anything in the account, never rotates or sets a password (it signs in with the one you type,
  not stored), never runs against a database that is not local without `--allow-remote` and the host typed back.
- Never queues an AI job (the recorded cards go in as `needs_review`, `done` or `failed`, so no worker picks them up),
  never calls a model, never writes a shared row that is not a catalog fact (a barcode, a TMDB or Open Library work).
- Never invents a detail: the manifest holds only what Ethan wrote, and fields may stay empty.
- Never chooses for you: an id whose title or year is not the manifest's stops the run; a near-identical shared release
  is a question, not a merge.
- The real manifest, photos and recorded cards are gitignored (`scripts/demo/collection.json`, `demo-photos/`,
  `demo-data/`, `.demo-user*.json`).

## Steps (in this order)

1. **Check, offline** (no network, no password, nothing written):
   `Set-Location backend; ..\.venv\Scripts\python ..\scripts\demo\import_demo.py --dry-run`. It validates the
   manifest, hashes every photo against the manifest, and prints the plan as if the account were empty.
2. **Local first**, against local Supabase (`npx supabase db reset` first, then the environment from
   `npx supabase status -o env` as in S10), with the fakes (no cost) or the real free catalogs:
   `..\.venv\Scripts\python ..\scripts\demo\import_demo.py --dry-run --read-account` (signs in, reads, writes nothing),
   then the same without `--dry-run`. `--fake-catalogs --fake-embeddings` run the fake TMDB, Open Library and
   UPCitemdb inside the process.
3. **Run it again**: the second run prints every line as SKIP and "Shared rows" unchanged.
4. **The cloud (D2)**: only after the migrations are pushed (a dry run and Ethan's yes first), with `--allow-remote`,
   the host typed back, the real UPCitemdb (about 12 of the day's lookups, paced 13 s apart) and real embeddings.
   `--dry-run --read-account` first.

The run stops, and says why, when a catalog id does not match, a catalog cannot be asked, a release looks like an
existing one, or the account is not the manifest's `expected_email`. Whatever was written stays and running again
continues from there.

## Known rough edges

- **Skipping goes by name and category** (a job, by its own key), so an item Ethan renames in the app is added again by
  the next run. Only run it again on purpose.
- **Barcodes and catalog works are checked before any private row is written,** but a barcode can only be checked by
  looking it up, so a wrong barcode can leave one shared release of that real code (a catalog fact) before the run stops.
- **"Local" means the host is exactly localhost, 127.0.0.1 or ::1** in the importer. The backend's own check
  (`supabase_is_local`, a prefix test) would accept `http://localhost.example.com`; not changed here.
- **People have no API yet,** so they go in through the database with the user's own token (row security applies); S14
  moves that to its API.
- **Not covered:** the cloud, real UPCitemdb, real embeddings, a real manifest (it does not exist yet), recorded cards.

# Several photos of one item demo (P1)

About two minutes, on the S10 setup (local Supabase with P1's migration, `npx supabase db reset`; fake worker, fake
catalogs, `EMBEDDINGS_FAKE=true`; no cost). The fake model reads a stack by its first photo, so this shows the flow,
not what the real model gets from a back photo.

## Steps

1. **The line.** Items › + › Choose photos (the Photos to read step since U2): "Each photo is its own item. Front and back of one thing? Stack them. Front and back is enough to identify it. Add detail photos later, on the card." (the last two sentences added in T5; after a camera shot the count reads "1 of 4 · front and back is enough") *Point out:
   nothing is grouped for you.*
2. **Stack from the library.** Choose 3 red photos and a blue one. Tap two red tiles (a tick on each), then **Same item**:
   one tile with "2 photos". Tap that tile: two tiles again. Stack all three red: "Upload and read 2 items (4 photos)".
3. **Stack from the camera** (phone): Take photo, then **+ Another photo of this item**, then **Next item**. At 4 photos
   the button gives way to "That's 4 photos, the most for one item."
4. **The waiting list.** Upload: the stack is one row, "3 photos · 1 item", its first photo as the thumbnail; the AI
   reads all three in one call (prompt v4) and gives one card.
5. **The card.** Under the photo, three thumbnails, "Main" on the first, "Main photo · 1 of 3". Tap the third, **Make
   main**. Save: the item page shows all three, the chosen one first.
6. **Add photo.** On the blue (single) card, **Add photo** and pick another picture: "Added photo · 2 of 2", and "Added
   photos are saved with the item. The AI doesn't read them." Save: the item has both.
7. **Not for shelves.** With a stack still in the list, switch to "Many items": "Only photos of one item stack", and
   the upload waits.

## Known rough edges

- **Stacks are not measured with the real model** (no answer key for front-and-back pairs yet); single photos at v4
  score as v3 did ([EVALUATION](EVALUATION.md#re-run-on-prompt-v4-2026-12-03-p1)).
- **Each photo of a stack counts toward the 200 a day**, and a retried stack counts them again.
- **An added photo on a card left open** (never saved or discarded) stays unattached in storage.
- **HEIC added on a card shows a blank thumbnail** in Chrome until saved (the server converts it).
- **"Make main" is on the review card only;** the item page's own (VISUAL_DIRECTION §7) comes with U3.
- **Not covered:** a real phone camera, the real model on a stack, the cloud (migration not pushed).

# Box sets demo (F5)

About three minutes: a box set found as its TMDB collection, saved as one release with all its films. Local Supabase,
the fake worker, the fake TMDB (`app/fake_catalog.py`, which has the collections) and `EMBEDDINGS_FAKE=true`, as in the
S12 demo: no cost. Photos: **yellow** = a 4K Lord of the Rings trilogy box set (the fake model's card says
`tmdb_collection`), **green** = Spirited Away.

## Steps

1. **The set, not chosen.** Items › + › Choose photos, a yellow photo; Review. "Which film is this?" starts with **The Lord of
   the Rings Collection · Whole set · 3 films, 2001 to 2003**, then the single films and None of these. Nothing is
   chosen. *Point out: the 2027 film is a single choice but not in the set: only films already out are in a box.*
2. **Pick it.** Its three films appear, ticked because the box lists them (F7); untick any not in your box (Untick all, then Save, says "Tick the
   films in your box"). Save.
3. **What it made.** Open the item (Items): "In this box · 3 films" and the three titles in order. One shared
   release, three works.
4. **Use it?** A second yellow photo, pick the set, Save: "This looks like a release that's already in the shared
   catalog" with "3 films: ..." under it. Use this one.
5. **A single film still works.** A green photo: Spirited Away is preselected as Best match; Save. Its item page says
   "Film · Spirited Away (2001)".

## Known rough edges

- **Checked against TMDB-shaped replies, not live TMDB.** Whether real TMDB finds each of Ethan's sets is his check.
- **TMDB has one collection per franchise** (every Pokémon film): since F7 only the films the box lists are ticked
  (below).
- **"None of these" on a set** shares no work since F7 (it shared the cleaned franchise title before).
- **Not covered:** linking a set to a barcode release on the scan page (unit tests only), a real phone, the cloud
  (migration not pushed).

# Box sets from the box demo (F7)

About three minutes, on the F5 setup (local Supabase, the fake worker, the fake TMDB, `EMBEDDINGS_FAKE=true`; no cost).
Photos: **yellow** = the 4K Lord of the Rings trilogy box (the box lists its three films), **purple** = a Studio Ghibli
4-film box TMDB has no collection for (four films, one misread as "Princess Mononoki", plus its discs and booklet).

## Steps

1. **The films from the box.** A yellow photo, Review. Pick "The Lord of the Rings Collection": its three films are
   ticked because the box lists them ("Ticked from what the box lists"). *Point out: with a franchise collection, only the
   box's films would be ticked, not all twenty.*
2. **None of these.** Pick None of these: **Films in this box** lists the three, each looked up alone, with "On the box:
   ..." under it. The line under sharing says the box's own name is not added as a title. Pick the collection again and
   Save (on "use it?", either answer).
3. **No collection.** A purple photo: Films in this box straight away. Three films ticked; "Princess Mononoki" is **Not
   sure**, with Princess Mononoke and Skip; the discs and booklet are not listed. Save: held, "Some films on the box are
   marked Not sure". Pick Princess Mononoke. **Add a film** "Castle in the Sky": not found, not linked. Save.
4. **What it made.** Open each item: "In this box · 3 films" and "In this box · 4 films", in the box's order.
5. **A box with no films.** Another yellow photo, None of these, Untick all: "No film ticked: the release is shared with
   no films." Save: one shared release with no films and no new title.

## Known rough edges

- **The real model** may leave `bundle_contents` empty on a real box: then a picked collection has every film ticked
  and the box list is empty (Add a film still works). Not measured; no eval in batch B2.
- **No list from the box at all** (the scan page, or a card the model left empty) ticks no film of a collection, as a
  list with no match does (Ethan, 2026-12-04); the scan page says a photo of the back gets them ticked. A release that
  already has films keeps them.
- **With no collection, the single films the box's name found are not shown;** Add a film finds a single film.
- **Not covered:** live TMDB, a real phone, the scan page with a collection.


# Barcodes read off photos demo (P2)

About three minutes, on the S12 setup (local Supabase, the fake worker, the fake UPCitemdb on 8002, the fake catalogs on
8003, `EMBEDDINGS_FAKE=true`; no cost). Photos: two drawn, made-up box photos in `frontend/src/lib/fixtures/`
(`make_barcode_photos.py` draws them): **barcode-box.jpg** prints the made-up code 200000001230, which the fake
UPCitemdb knows as "Test Pattern (Blu-ray)"; **plain-box.jpg** is the same box with no barcode. Both are green, so the
fake model answers with its film-on-disc card.

The fake worker asks UPCitemdb only when `UPCITEMDB_URL` points at a local stand-in; against the real one it uses only
the shared catalog and the cache, so a walk never spends the real daily lookups.

## Steps

1. **The counters.** Items › + (the add-items sheet since U2): under Take a photo, "Photos read today: 0 of 200"; under Scan a barcode, "Barcode lookups
   today: 0 of 20".
2. **Read on the device.** Items › + › Choose photos: both. The barcode photo's tile says **Barcode read** at once;
   the plain one says nothing. Tap "Many items": the label goes (a shelf photo never takes a code). Back to One item,
   Upload and read 2 photos. *Point out: no network and no AI read the code; it is the scan page's decoder.*
3. **The card.** Review the barcode photo: "Found by barcode 200000001230, read off the photo", **Test Pattern**,
   Made-up Studio, with **Use it** and **Not this one**; nothing is linked yet and Save waits for one of them. Tap Use
   it: the release's format and edition go in and "Which edition is yours?" is on top. The rest of the card is the
   AI's. Which film: pick one (nothing is linked unless picked). Save: the item is your copy of that release, with the
   barcode.
4. **No code, no change.** The plain photo's card is exactly as before (no barcode, the share box).
5. **The counters moved.** Items: "Photos read today: 2 of 200", "Barcode lookups today: 1 of 20".
6. **Free the second time.** Upload the barcode photo again: the shared catalog answers (the worker's log says "found in
   releases") and the lookups counter stays at 1. On its card, **Not this one**: the release and the barcode go, and the
   share box is back; Undo offers them again (Use it or Not this one).

## Known rough edges

- **A code read off two items** stays with the first; the second tile says "Same barcode as another photo; read once".
- **The per-minute cap is app-wide (5):** a batch of more barcode photos waits up to 75 s each in the worker. While the
  app's daily budget is spent or the catalog asked us to wait, Items says "Barcode lookups are paused for everyone
  until ...".
- **"Barcode read" is the device's reading only;** whether the catalog knows it shows on the card.
- **The counters are the last 24 hours,** as the limits count them, called "today".
- **Not covered:** an iPhone decoding a 12 MP photo (the ponyfill), real UPCitemdb, the real model, the cloud.


# Full price and the item page's icons demo (R1)

About three minutes, on the S12 setup (local Supabase with R1's migration, the fake worker, the fake catalogs,
`EMBEDDINGS_FAKE=true`; no cost). Photos: two **green** ones (the fake model's Spirited Away on disc). Prices here are
made up.

## Steps

1. **Both prices on a card.** Review the first green photo: answer Format (Blu-ray). Under Acquired and Where from:
   **Price paid** ("Only you see this.") and, because the card shares the release, **Full price** (US dollars only for
   now, Ethan 2026-12-04). Type 39.99 and 59.99, Save. *Point out: what you paid stays on your item; the full price goes on the
   shared release, once.*
2. **Kept, and said so.** The second green photo: Blu-ray, Price paid 30, Full price 49.99, Save, then **Use this one**
   on "This looks like a release that's already in the shared catalog". The saved line says "The shared catalog already
   had a full price for this ($59.99), so it was kept."
3. **The item page.** Open the first item: **Price paid $39.99** and **Full price $59.99** with the tag icon, and under
   them **You paid $39.99 · $20.00 off (33%)** in the `good` colour. An item with a giver shows **From** ("Aunt ·
   Birthday 2026") and **Thank-you** ("Not sent yet") with the gift icon. (No screen sets a giver yet, S14; for the demo
   set one with the API, `PATCH /api/items/{id}` with `giver_id`. Since G1: the From picker sets givers, From is a
   chip per giver and the thank-yous are a card of their own, a row per person; see the G1 demo.)
4. **Read-only on another copy.** Open the second item, Edit: Full price reads "$59.99, from the shared catalog", with
   nothing to type. Change Price paid to 25 and Save: "You paid $25.00 · $34.99 off (58%)".

## Known rough edges

- **Price paid has no currency of its own;** it is taken as USD, so the saving line shows only when the full price is
  in USD too, and only when you paid less.
- **A full price is filled once and never changed** from the app; a wrong one is fixed in the database for now. So it
  must be more than 0 and at most 1,000,000, and a price that can't be saved (39.999, 59,99) holds the Save.
- **"Save without sharing"** (when the duplicate check can't run) says a typed full price isn't saved.
- **The full price is added after the item is saved;** if that step fails, the item is still saved and the note says
  to try again from Edit.
- **The old top bar fits from 390 px** (the spec's phone); on a 360 px phone it still scrolls sideways a little until
  U1 replaces it.
- **Not covered:** a real phone, the real model, the cloud (the migration is local until Ethan's yes), a group photo's
  rows (they have no release, so no Full price).

# Front door demo (U6)

About two minutes: the front page, the log-in page, and the way in and out. No cost, no photos, no model. Runs on the
core demo's setup (local Supabase, the backend and the frontend, pointed at the local stack as in the S10 demo: the
dev frontend defaults to whatever `frontend\.env.local` says, so set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`
first for a local walk).

## Steps

1. **Signed out, open the app.** Open http://localhost:5174/ in a window with no session: it lands on **/welcome**, not on a
   form. Top bar (the jar and "Provenance" left, a green **Log in** right), the big jar, "Know exactly what you have.",
   "How it works" in three steps with a picture each (front, back and a barcode; a box set's films ticked; set progress
   and thank-yous), the three tabs, "Private by default.", and "Ready when you are." with the credits.
2. **Scroll.** The top bar stays; its Log in is the same green button as the one under the headline and the one at the end.
3. **Phone and laptop.** Narrow the window under 1024 px: the jar moves above the headline and the steps stack; the content is
   the same. Wide: words left, the 300 px jar right, steps and tabs in threes.
4. **Log in from the bottom.** The page is its own: the wordmark top left with a back arrow (to the front page), an 80 px jar
   over "Welcome back" (on a laptop a panel with the big jar beside the form), then Log in | Create account.
5. **Log in.** You land on Items. Open /welcome by hand: it sends you straight back to Items.
6. **Sign out** (top bar): you land on /welcome. Open /items/anything signed out: it goes to the log-in page and, after logging in, back there.

## Known rough edges

- **No IGDB credit** until video games have a catalog (Ethan, 2026-12-04); the board had one.
- **The pictures are made-up stand-ins** (gradients in the scheme's colours, not photos), and the words are the board's first drafts.
- **No "show password"** and no "How it works" link in the bar yet (Continuity has both; not in the board).
- **The old top bar fits from 390 px** (the spec's phone); on a 360 px phone it still scrolls sideways a little until
  U1 replaces it.
- **Not covered:** a real phone, the cloud project, the Home Screen install and motion (U6's polish stays open).

# Collections demo (S14a)

About four minutes: nested collections, their counts and covers, and a link anyone can open. No cost, no model. Runs
on the core demo's setup against the local stack (as in the U6 demo: set `VITE_SUPABASE_URL` and
`VITE_SUPABASE_ANON_KEY` for the frontend, and the backend's `SUPABASE_*` for local Supabase), with five or six items,
most with a photo.

## Steps

1. **Collections** (top bar, until U1 makes it home): "No collections yet" and **New collection** beside the title.
2. **New collection:** name it "Anime and manga", Inside "Nothing (top level)", tick one thing in the tick list (search
   it by a word of its name); the button says "Make it · 1 thing". It opens the new collection: the stat row reads 0 · 1 · 0.
3. **Add → New collection inside:** "Manga", Inside already set to Anime and manga, tick a thing. Then from Manga,
   **Add → New collection inside** again: "Trigun" with three things.
4. **Two deep.** On Trigun, Add has no chevron and goes straight to Add things: there is no "New collection inside".
   Back (top left) to Manga, then Anime and manga: Collections inside 2, Things 5 (every level below), and Collections
   shows "5 things" on its tile, the four newest things' photos as a 2 × 2 grid (CK1).
5. **Cover photos:** Trigun's More → Change the cover photos, tick one: Manga's tile of Trigun leads with it. Since CK1
   the list holds everything inside, from the collections below too (see the CK1 section).
6. **Move:** Trigun's More → Move offers Top level and the collections it can fit into (never one that would make it
   three deep). Move it and back.
7. **Share by link:** Manga's More → Share by link says what is shared, then **Make the link and copy it**. Open the link
   in a private window: the front door's bar and the collection laid out like its own page (since CK3: the stat row, the
   Show switch, Trigun as a tile that opens inside the link; see the CK3 section). No prices, places, notes or givers. In the signed-in window the bar's button is **Open Provenance** instead of Log in.
   **Stop sharing**, reload the link: "This link doesn't work any more".
8. **Delete the middle one:** Manga's More → Delete starts on Cancel and says "The collection inside it goes too. Your
   things are kept". Delete: you land on Anime and manga; Trigun is gone; Items still has every thing.

## Known rough edges

- **Taking a thing out of a collection** is on the item page's In collections chips since CK1 (see that section).
- **The shared page's photos last ten minutes**; a photo that fails after that fetches fresh links once (at most once a
  minute), so a page left open mostly heals itself; one that fails again within the minute keeps its tint.
- **The old top bar fits from 390 px** (the spec's phone); on a 360 px phone it still scrolls sideways a little until
  U1 replaces it.
- **Not covered:** a real phone, the cloud (the migration is local until Ethan's yes), the frame U1 brings (tab bar,
  floating +).

# Occasions and people demo (S14b)

About three minutes: Items by occasion and by person, an occasion's page with its thank-yous, and tidying up (merge,
rename, delete). No cost, no model. Runs against the local stack as the Collections demo does. Things get an occasion
from a review card, the scan page or the D1 import, but a giver only from the D1 import or the API (no screen sets one
yet); for a quick demo, make a wedding occasion and three or four people (`POST /api/people`) and give five or six things
an occasion and a giver (`PATCH /api/items/{id}`).

## Steps

1. **Group by occasion.** Items: the switch under the search says Category · Occasion · Person. Tap **Occasion**: the
   newest occasion first, and "No occasion" last. Fold "Our wedding": its heading shows three small photos. Tap
   **Person**, then back to **Occasion**: each grouping keeps its own folds on this device, and so does the choice.
2. **Fold all.** The quiet line's "Fold all" folds every group and becomes "Open all".
3. **Open "Our wedding".** A group's **Open** goes to its page: the date and how many things, the Thank-yous section
   (changed in CK2: see the Thank-yous demo below), then every thing as a tile with "From ‹giver›".
4. **Mark a thank-you sent.** Changed in CK2: **Mark sent** asks first, with the date (the Thank-yous demo below).
5. **Merge two people.** Open a duplicate person (Person grouping → Open), More → **Merge into…**, pick the one to keep,
   Merge: you land on the kept person's page, "Merged … 1 thing moved here", their things together.
6. **Rename and delete an occasion.** On an occasion's page, More → Rename. Then More → Delete: it starts on Cancel and
   says the things are kept. Delete: back on Items, those things are under "No occasion".

## Known rough edges

- **No screen sets a giver yet** (not the add form, Edit or a review card): givers come from the D1 import or the API.
- **Grouping covers the loaded things** (50 at a time, "Load more"), as the category grouping always has.
- **The thank-yous leave out inheritances** (an occasion of kind Inherited): its switch starts off, as every kind but
  weddings, showers and graduations (CK2).
- **Not covered:** a real phone, the cloud (the migration is local until Ethan's yes), the frame U1 brings.

# Already own it? demo (AO)

About three minutes: the question before saving, on every place an item is added. No cost, no model: the S12 setup
(local Supabase, the fake worker, the fake TMDB and UPCitemdb, `EMBEDDINGS_FAKE=true`). Photos: two **green** ones (the
fake model's Spirited Away on disc) and one grey photo sent as **Many items** (the fake shelf).

## Steps

1. **The barcode card.** Scan a barcode, type `826663208511` and save the card. Type it again: right under "Found by
   barcode", "You have this already: Nausicaa …, the same release", with **Save another copy** and **Open the one I
   have**. *Point out: it asks in the store, before anything is saved; it never stops you.* Open the one I have opens a
   new tab, so the card stays as it is.
2. **Another format.** Review the first green photo: Blu-ray, Save (shared, as in S12). Review the second: "You have
   Spirited Away on Blu-ray already". Pick DVD: "You have Spirited Away on Blu-ray; this is the DVD." **Discard this
   photo** opens the card's Discard sheet; Cancel, then Save another copy.
3. **The shelf.** Review the shelf: the Spirited Away row has a **You have this** mark and stays ticked. Tap the mark:
   the question, with **Keep it in the list** and **Leave this one out** (the photo holds the other rows too).
4. **Add by hand.** Type "Two slice toaster, chrome", pick Kitchen › Appliances: once both are set, the question appears
   above the form ("a close name in the same category", from the shelf's toaster).
5. **A code the catalog doesn't know.** Scan a code you saved earlier by hand (kept with the item, as from a scan
   miss): "This barcode isn't in the catalog yet", then "You have this already: ‹name›, the same barcode" above
   Photograph the box and Add by hand.
6. **A sequel is not a copy.** With Toy Story 2 on Blu-ray, a card for Toy Story 3's release asks nothing: a card that
   knows its release or film never asks by name.
7. **Two tabs.** Open a card in two tabs, save it in one, then Save in the other: it asks once more ("Also: …"); the
   next tap saves. *Point out: a match you've already been shown never asks twice.*

## Known rough edges

- **The close-name threshold is a placeholder** (0.45, `OWNED_NAME_THRESHOLD`) until the Eval after D1's import picks
  it from real items with `scripts/owned_threshold.py`.
- **Only my own items are compared:** another user who owns the same release is never mentioned, either way.
- **Open the one I have is a new tab** on a phone too (in the installed app it opens the browser).
- **Not covered:** a real phone, the real model and catalogs, the cloud (the migration is local until Ethan's yes).

# Sets demo (S15a)

About three minutes: the Sets tab, a ready-made set from the film catalog, and a set of your own. No cost, no model:
local Supabase, the fake TMDB (`app/fake_catalog.py` on 8003, which has the Lord of the Rings collection),
`EMBEDDINGS_FAKE=true`. Have a few things saved first (a few manga volumes with photos, and one Lord of the Rings film
saved with its catalog film, as in the F5 demo).

## Steps

1. **The tab.** Sets (in the top bar until U1): "No sets yet", with New set beside the title.
2. **Find a ready-made one.** New set, type "Lord of the Rings": "The Lord of the Rings Collection · 3 pieces · Films,
   from TMDB" (the announced film isn't a piece), with TMDB's notice under it. Pick it: it's on the tab, "1 of 3 · 33%"
   with your film. *Point out: the first person to add a collection makes it a shared checklist; everyone after gets the
   same one.* New set again and search: the same set, now "In your sets". Picking it again adds nothing.
3. **Make your own.** New set, Not here?, Make your own. Name "Trigun manga"; piece 1 "Volume 1", then Enter twelve
   times: Volume 2 to Volume 13, numbered. Tap the box beside Volume 2, search "vol 2", tick it, Fill piece 2; the same
   for 3 and 4. "Make the set · 13 pieces". The tile: the three photos and "3 of 13 · 23%". *Point out: only you see this
   set, and its pieces are just names; nothing goes into the shared catalog.*
4. **Filter and sort.** The filter button (a panel under it on a laptop, a sheet on a phone): Show In progress, Have at
   least 2 (only Trigun), Reset; drag Done's left handle to 30% (only the trilogy); Sort by Name. The quiet line says
   what's on: "In progress · sorted by name". "Show N sets" closes it.

## Known rough edges

- **A set's tile opens its page** (S15b, next section): rename, delete, Remove from my sets and filling a piece later are there.
- **Under 430 px the top bar has no About link** until U1 (Collections, Sets and Sign out fill it; since CK1 no Items
  link either, the wordmark goes there); /about still works.
- **Not covered:** a real phone, the real TMDB (only the fake), the cloud (the migration is local until Ethan's yes).

# A set's page and the item page's sections demo (S15b)

About four minutes: what am I missing, the item page's In sets and In collections, and the queue load test. No cost, no
model: local Supabase, `EMBEDDINGS_FAKE=true`, the fake TMDB (`app/fake_catalog.py` on 8003) for the trilogy. Have the S15a
demo's sets (the Lord of the Rings set with one film saved, "Trigun manga" with 13 pieces and volumes 2, 3 and 4 filled), a
Ghibli-style box saved with its films, and a collection Anime and manga › Manga › Trigun.

## Steps

1. **A set's page.** Sets, tap "Trigun manga": "‹ Sets" and More, the stat row **4 Have · 9 Still need · 31% Done**, "In
   your collections: Trigun" (a link), "Search this set", "In number order". The tiles run 1 to 13: your volumes as photo
   tiles ("#2"), the pieces you lack as dashed tiles with the number big and the name under it. No add button.
2. **Fill a piece from its missing tile.** Tap the dashed "1 · Volume 1": **Fill this piece**, "#1 · Volume 1", your things
   in a list. Tick one, tick another (the tick moves: it is one choice), "Fill piece 1". The page says "Filled.", the tile is
   now your thing, and the stat row is 5 · 8 · 38%. To undo it, open that thing's page: under **In sets**, the set shows
   **Take it out of this set** (only where you filled a piece with it by hand). The sheet starts on Cancel; "Take it out"
   empties the piece, the stat row goes back to 4 · 9 · 31% and the thing is kept.
3. **The trilogy with one film.** Sets, "The Lord of the Rings Collection": one photo tile "#1" and two dashed tiles named
   for the missing films. More has only **Remove from my sets** (a ready-made set can't be renamed or deleted; it comes
   off your tab with any pieces you filled by hand).
4. **An item in two sets.** Open the box item: **In sets** lists "Studio Ghibli films · 4 of 9" with a strip of nine cells (the
   box's four solid, the rest dashed) and "This box is #4 to #7 · still need #1, #2, #3, #8 and #9", and "Trigun manga ·
   5 of 13" if you filled a piece with it ("This is #1 · still need #5, #6, ..."). Another piece you own shows as a paler
   cell. Tap the set's name to go to its page. "Add to a set": pick a set, then which piece it fills. A set you only
   have through the thing's film has no "Take it out" (nothing was chosen by hand).
5. **A nested collection.** Under it, **In collections**: a chip "Anime and manga › Manga › **Trigun**" (the last name in
   bold). "Add to a collection" lists every collection with its full path; pick one and its chip appears.
6. **Rename and delete.** On your own set: More, Rename (Enter saves); More, Delete: the sheet starts on Cancel and says the
   things are kept. Delete takes you back to Sets.
7. **The load test** (the terminal, not the app): `.venv\Scripts\python scripts\load_test_queue.py` makes 100 jobs, runs two
   fake workers and prints PASS with the time ([docs/LOAD_TEST.md](LOAD_TEST.md)). It uses a throwaway local user and cleans up.

## Known rough edges

- **Only sets on your Sets tab count**, for "In sets", a set's page and (since CK1) a collection's Sets count (Ethan,
  2026-12-04).
- **"Remove from this collection"** on the item page's chips came in CK1 (see that section).
- **A box that holds several pieces is one tile** on the set's page, with all its numbers ("#4 to #7"), not four.
- **A set with a 500-piece strip** draws very thin cells (the strip stays one row).
- **Not covered:** a real phone, the real TMDB (the fake only), the cloud, and the real model in the load test.


# Check fixes demo (CK1)

About three minutes: the fixes from Ethan's check of batch C. No cost, no model: local Supabase, `EMBEDDINGS_FAKE=true`,
the fake TMDB (`app/fake_catalog.py` on 8003). Have the Lord of the Rings 4K box saved with its three films, Trigun
Deluxe 1 and Trigun Maximum Deluxe 1 to 5 as one set, Akira 1, and a collection Anime and manga › Manga › Trigun with
Akira 1 in Manga and the Trigun books in Trigun.

## Steps

1. **A film series counts the box.** Sets, New set, search "Lord of the Rings", Add: the set's tile says **3 of 3 · 100%**
   (the box's films are the collection's films; nothing new is made).
2. **Sets' defaults.** Sets opens on "All sets · sorted by closest to done". Filter: Done has marks at 0, 25, 50, 75 and
   100% with labels; drag a handle between two marks, it stops there. Reset goes back to All and Any.
3. **Fold all · Open all.** Items, grouped by category: the two buttons fold and open every group.
4. **Merge into… starts empty.** Group by occasion, open one, More, Merge into…: "Choose an occasion", Merge greyed out
   until you pick. Close it without merging.
5. **Covers from inside.** Collections: each tile is a 2 × 2 of photos. Open Anime and manga, More, Change the cover
   photos: everything inside is listed with where it is ("In Manga › Trigun"). Tick Akira 1 and Trigun Deluxe 1, Use
   these 2 things: the tile leads with them and the newest two fill the rest. A fifth tick does nothing.
6. **Remove from this collection.** Open Trigun Deluxe 1: under In collections, tap × on "… › Trigun". The sheet starts on
   Cancel; Remove: that chip goes, the Manga chip stays, and the thing is still in Items.
7. **The top bar.** Items · Collections · Sets · About · Sign out. On a phone (under 430 px) Items and About step out;
   the wordmark goes to Items.

## Known rough edges

- **No Items link under 430 px** until U1's tab bar: the wordmark is the way to Items there.
- **A cover thing that leaves the collection** stops being a cover (put back later, it isn't one again unless chosen).
- **Uploading a cover photo** is CK3.
- **Not covered:** a real phone, the real TMDB (the fake only), the cloud.

# Thank-yous demo (CK2)

About three minutes: thank-yous that are opt-in per occasion, dated, and marked several at once. No cost, no model:
local Supabase and the API as in the S14b demo above. Have a wedding (kind Wedding) and a birthday (kind Birthday),
three or four people, and five or six things from each with a giver (`POST /api/people`, then `PATCH /api/items/{id}`
with `occasion_id` and `giver_id`; no screen sets a giver until G1), and one thing at the wedding with no giver.
(Since G1 a giver is set with `givers: [{"person": <id>}]` on `PATCH /api/items/{id}`, or on the From picker, and a
thank-you is marked per person: the rows below are one per person and thing.)

## Steps

1. **The wedding's page.** Items, group by Occasion, Open "Our wedding": **Thank-yous** with the gift icon, the switch
   "Thank-yous for this occasion" on (a wedding starts on), **Thank-yous to send · 5** open and **Sent · 0** folded, then
   every thing as tiles, the one with no giver too.
2. **Mark one sent, on another day.** Mark sent on one row: the sheet asks "Mark the thank-you for … sent?" with focus
   on Cancel and **Sent on** today. Change the date, Mark sent: the row moves to Sent; open Sent: "Sent ‹date› · From …".
3. **Several at once.** Select, tick two, **Mark 2 sent**, confirm: one call, both move. *Point out: if one of them was
   changed in another tab meanwhile, nothing is saved and the page names it; try that by editing one in another tab
   first.*
4. **Undo.** In Sent, Undo: "It goes back to Thank-yous to send, and its date (…) is cleared."
5. **The switch.** Turn the switch off: the ones to send go; Sent stays, a record with its dates and Undo. Open a
   birthday: the switch is off and there are no thank-yous, until it is turned on. *Point out: merging two occasions
   whose switches differ says which one the things will follow.*
6. **One gift on its own.** Open a birthday gift: under From, **Needs a thank-you** says "As “Birthday 2025”" and is
   off. Turn it on: "On for this one; “Birthday 2025” has thank-yous off", and a "Thank-you · Not sent yet" row. It now
   shows on the birthday's page under Thank-yous to send.
7. **A new occasion's kind.** On Add or a review card, "+ New occasion…" has a Kind (Graduation and Shower are new; a
   wedding, a shower and a graduation start with thank-yous on).

## Known rough edges

- **One giver per thing** until G1, which adds several givers, groups and a thank-you per person (and the From picker).
- **Thank-yous marked before CK2 have no date:** they show as "Sent".
- **Undo is one at a time;** Select is for marking sent.
- **Not covered:** a real phone, the cloud (the migration is local until Ethan's yes), the frame U1 brings.

# Collection views demo (CK3)

About four minutes: an uploaded cover, Everything inside with Arrange by and Order, and the shared link laid out like a
collection. No cost, no model: local Supabase as in the S14a demo, with Anime and manga › Manga › Trigun (Trigun Deluxe
1 and Trigun Maximum Deluxe 1 to 5 in Trigun, Akira 1 and Trigun Deluxe 1 in Manga, a poster in Anime and manga) and a
small photo of a shelf on the laptop.

## Steps

1. **Upload a cover.** Trigun's More → Change the cover photos: **Upload a photo · Choose things**. Upload a photo →
   Choose a photo: the tile previews it; **Use this photo**. Back on Manga, Trigun's tile is the photo, filling it.
   *Point out: it is cleaned like an item photo (upright, at most 2048 px, no EXIF or GPS) and private.*
2. **The chosen things wait underneath.** Open the sheet again: it opens on Upload a photo with **Remove the photo**;
   Choose things says "Your uploaded photo shows while it is set". Remove the photo: the 2 × 2 mosaic is back.
3. **Everything inside.** On Anime and manga, Show **Everything inside**: every thing at every level once, under
   foldable headings by collection ("Manga", "Manga › Trigun", "Anime and manga"), each tile tagged top left with where
   it is (one line; a long path ends in "…", the whole of it on hover). Filter and sort: **Arrange by** Category or
   Item (one grid); **Order** A to Z, Z to A, Newest, Oldest
   (the groups too). Fold all, Open all. Reload: the choices are kept for this collection on this device.
4. **The shared link.** Share Anime and manga, open the link signed out (a private window): "Shared by link · read
   only", the stat row, the Show switch with its sort, Manga as a tile. Open Manga, then Trigun: each opens inside the
   link (`/s/<token>/<id>`) with "‹ parent" back. Everything inside works there too.
5. **A link that doesn't work.** Change the id in the address to another collection of yours (Books): "This link
   doesn't work any more", the same as a wrong link.

## Known rough edges

- **A thing in two collections inside** shows once, under its first place (this collection itself, then by name), and
  its tag names that place.
- **Removing the cover doesn't ask first**; the photo is deleted from the app (your own copy is untouched).
- **Light mode at 390 px** was walked with the dark rules switched off in a frame, not by the system setting.
- **Not covered:** a real phone, the cloud (the migration is local until Ethan's yes), HEIC covers (the backend takes
  them, as for item photos; the preview in some browsers is the tint).

# Several givers and groups demo (G1)

About five minutes: a thing from several people, a group that gives ("Aunts and Uncles"), a thank-you per person, and
the pages that come with it. No cost, no model: local Supabase and the API as in the S14b demo. Have a wedding (kind
Wedding), five made-up people (Aunt Sue, Uncle Bob, Aunt May, Cousin Al, Sam Carter), a group "Aunts and Uncles" of the
first three (`POST /api/groups {name, members}`), and at the wedding a gift from the group, one from Aunt Sue and Sam
Carter, one from Cousin Al alone, and one from the group (Aunt Sue and Uncle Bob only) with Cousin Al
(`PATCH /api/items/{id}` with `givers`).

## Steps

1. **Items by Person.** Group by Person: "Aunts and Uncles" is a heading of its own with the group icon; the thing from
   the group and Cousin Al shows under both headings, the one from Aunt Sue and Sam Carter under each of them.
2. **The item page.** Open that thing: **From** is chips, "Aunts and Uncles" (group icon, opens its page) and "Cousin
   Al", then the occasion. The **Thank-yous** card has a row per person; the group's people fold under "Aunts and
   Uncles · 0 of 2 sent". Open it, **Mark sent** on Uncle Bob: CK2's sheet asks first (focus on Cancel, Sent on today);
   the row says "Sent ‹date›" with Undo and the fold "1 of 2 sent".
3. **Who was in it for this gift.** Edit: under the From picker's "Aunts and Uncles" chip, tick Aunt May in too. Save:
   "1 of 3 sent", and Uncle Bob's thank-you is still sent.
4. **The From picker.** Add an item: From has the search "Find or add a person or group", **Groups** (each with who is
   in it) then **People**, ticks, **New person** (what you typed becomes the name) and **New group…** (a name and who is
   in it), and "Pick as many as gave it. Each gets their own thank-you." Save: From shows the chips.
5. **A group's page.** Open "Aunts and Uncles": eyebrow Group, "3 people · 2 things from the group", the people as chips,
   the thank-yous a row per person and thing (Select marks several), then the things. **Change who's in it**: take Aunt
   May out, add Cousin Al. The sheet says "The 2 gifts so far stay as they were"; after saving, the old gifts still list
   Aunt May. More has Rename and Delete only.
6. **A person's page.** Open Aunt Sue: "Aunt · 1 thing from them · 2 with a group", "In Aunts and Uncles", her
   thank-yous (the group ones say "With Aunts and Uncles"), "From Aunt Sue", then "With Aunts and Uncles · 2", which
   folds with three small photos.
7. **Delete a group.** On a group's page, Delete: "Its 1 gift stays, as a gift from each person who was in it." After
   it, that thing's From lists each person.
8. **All or nothing** (the review). Edit a thing: change its name and tick Sam Carter. In another tab, delete Sam
   Carter. Save: "Someone you picked isn't there any more…", and nothing is saved (the name too). Take the "Someone"
   chip out and Save: it goes through. A group with no one in it shows greyed ("No one yet") and can't be ticked.
9. **Changed elsewhere.** Edit a thing; in another tab add Cousin Al as a giver. Save: the conflict panel lists
   "From", and "Save my changes on top" shows Cousin Al. Group by Person: the filter's "Show N things" counts a thing
   under two headings once.

## Known rough edges

- **The many-items review grid** (several things in one photo) has no From picker yet; the one-item review card does.
- **Someone taken out of a group** keeps their thank-yous for its gifts so far; the group's page still lists them there.
- **Light mode at 390 px** was walked with the dark rules switched off in a frame, not by the system setting.
- **Not covered:** a real phone, a review card confirmed through the fake worker in the browser (the API and the
  database tests cover confirm with givers), the cloud (the migration is local until Ethan's yes).

# The frame demo (U1)

The app's frame from batch run U ([record](../progress/u1-frame.md)). Fakes are enough: any local account with a few
things, a collection two deep and a set.

## Steps

1. **Home is Collections.** Sign in: the page is Collections. On a phone the top bar has the bell jar wordmark and your
   initial; the tab bar has Collections, Items and Sets. Scroll: the page name fades into the bar once the big title
   is under it, and the + slides away, coming back when you stop or scroll up.
2. **The right tab.** Open a collection, a set and an item: the tab bar keeps Collections, Sets and Items lit. The back
   row says where Back goes ("‹ Collections", "‹ Sets").
3. **Back keeps your place.** On Items scroll well down, open a thing, tap Back: Items is where you left it.
4. **Account.** Tap your initial (or the account at the foot of the rail on a laptop): you, On your phone, Your data,
   About, Credits and Sign out. Escape or the round close button closes it and the focus goes back. `/about` opens it.
5. **Laptop.** At 1024 px and wider the rail replaces both bars; with a photo waiting it says "1 photo waiting for you ·
   Review them". Each page's add button sits beside its title; there is no +.
6. **Nothing here.** A made-up address shows "Nothing here" with a link home.

## Known rough edges

- **Items' +** opens the type-it-in form until U2's add-items sheet.
- **Not covered:** a real phone (the walk used frames at 390 and 320 px), swipe to close, reduced motion.

# Adding and Review demo (U2)

The add-items sheet and Review from batch run U ([record](../progress/u2-add-review.md)). Fakes: the fake worker
(`python -m app.worker --fake`) against local Supabase; any photos.

## Steps

1. **The sheet.** Items › + (on a laptop, Add items beside the title): Take a photo, Choose photos, Scan a barcode, Type
   it in, each with its line and today's count ("Photos read today: 0 of 200"), and "Photos are read for you and come
   back as cards to check, under Review."
2. **Photos to read.** Choose photos: three. The sheet moves to "Photos to read". Select two, **Same item**: one tile
   with a count; tap it to unstack. Many items explains its cost. Close the sheet: it asks first, starting on Cancel.
3. **Upload.** Upload and read: the sheet closes and Review opens (changed 2026-12-09), with the photos being read, then
   ready once the fake worker is done. Back on Items, the Review line says "2 photos waiting for you".
4. **Review.** The page lists each photo with Review, Try again or Add by hand, and Discard; a card's back
   row says "‹ Review". Nothing waiting: "Add items" opens the sheet.
5. **A barcode not in the catalog.** Scan, type a code the fake catalog doesn't know, Photograph the box: the sheet
   opens on the photo step with the barcode kept ("Don't keep it" drops it).

## Known rough edges

- **The review card** keeps today's look until U5.
- **Not covered:** a real phone's camera and HEIC photos, the real worker, swipe to close.

# The item page demo (U3)

The one item page from batch run U ([record](../progress/u3-item-page.md)). Local Supabase with the photo-turn migration
(`npx supabase db reset`); one thing with three photos, in a set and a collection, with a giver and a price.

## Steps

1. **The frame.** Open the thing: its main photo on a blur of its own colours, "Main photo · 1 of 3", Turn and Full
   screen at the bottom right. Tap Turn twice: it turns a quarter each time. Leave and come back: it is upright again.
2. **Full screen.** Tap the photo: black, "1 of 3"; the arrow keys (or a swipe) move between photos, Escape (or a pull
   down) closes it and the focus goes back.
3. **Make main.** Tap the second thumbnail, then Make main: it is first, and the Items tile follows.
4. **Turn for good.** Edit: under a photo, Turn, then Save. The thumbnails, the Items tile and the collection's tile show
   it turned; Turn it on round to undo it.
5. **Changed elsewhere.** Open Edit in two tabs and save both: the second shows the conflict panel inside the sheet.
6. **Delete.** More ⋯ › Delete: the sheet starts on Cancel and says how many photos go with it. More lists Edit first
   too (2026-12-09).

## Known rough edges

- **Edit at 390 px** fits two photos to a row (each has three buttons under it).
- **Full screen on a phone:** the next button sits over the photo.
- **Not covered:** a real phone's pinch and double tap, the real worker reading a turned photo, the cloud (the migration
  is local until Ethan's yes).

# Fixes from Ethan's check of batch U (2026-12-09)

[Record](../progress/u-check-fixes.md). Local Supabase with `20261209100000_reread_intake_job.sql` (`npx supabase
migration up`), the fake worker; any photos.

## Steps

1. **Upload goes to Review.** Items › + › Choose photos, two photos, Upload and read: Review opens and shows them being
   read, then ready.
2. **Several added photos.** Open a card, **Add photos**, pick three at once: "Adding 1 of 3…" and three thumbnails. Reload
   the page: all of them still show (they are signed again).
3. **Read again.** On a card where the AI asks something, change a field, then **Add a photo and read again** and pick
   the back of the box: the page says it is waiting for the AI, then the new card comes back read from both photos, your
   change replaced, the added photos kept, "1 more fits" or "2 more fit".
4. **Edit in More.** An item's More ⋯: Edit, then Delete.

## Known rough edges

- **The iPhone's Choose photos** picking one at a time: see the record for the cause found on the phone.
- **Read again** spends one more AI read of every photo of the card (a few tenths of a cent); it counts toward the daily
  limit, a little over when the card was made the same day.
- **Not covered here:** the real model reading again (one paid check, see the record), a real phone.

# Cutouts demo (V4a)

[Record](../progress/v4a-cutouts.md). Local Supabase with `20261209120000_photo_cutouts.sql` (`npx supabase db reset`
or `npx supabase migration up`), pointed at as in "AI intake demo (S10)" above; the fake intake worker for step 3, and
the cutout worker with `--fake` (no model, local only, under a second a photo) or without it (the real BiRefNet model,
about 30 to 45 s a photo, free; [RUNNING.md](../RUNNING.md#5-cutout-worker-takes-the-background-off-photos)). Don't
start the cutout worker yet.

## Steps

1. **The add form.** Items › + › Type it in. Name it, pick a category, Choose photos: two. Each photo row has a **Cut
   out** switch; the first (the main photo) is on, the second off. Turn the second on too, Save item.
2. **Waiting.** The item page shows the photo as taken and under the frame a thin bar and "Cutting out 1 of 2 · about 2
   min left"; the thumbnails carry a small dot. Leave it two minutes: "Waiting for the cutout worker".
3. **Run the worker.** In a terminal, `..\.venv\Scripts\python -m app.cutouts --fake --once` (from `backend`). Within
   five seconds the page catches up: the main photo cross-fades to its cutout (a quarter second), the thumbnails show
   the cutouts, the line goes away. The page stops checking once nothing is waiting, and while the tab is hidden.
4. **Tiles.** Put the item in a collection. Its tile shows the cutout over the item's tint with a soft shadow, with room
   for the name; the collection's 2×2 cover does too.
5. **The review card.** Items › + › Choose photos, a red photo (a Switch game to the fake model), Upload and read,
   Review. Under the photo: Cut out, on. Save item, run the cutout worker once more: the new thing's tile is the cutout.
6. **Edit.** On the first item, Edit: each photo has Cut out. Turn the second off, Save: its thumbnail is the photo as
   taken again. Turn it back on and Save: the cutout is back at once (the file was kept).
7. **Failed.** A photo the worker gave up on (three tries) says "Couldn't cut this one out" under the frame, with **Try
   again**; tap it and the line comes back.

## Known rough edges

- **The fake cutter** keeps whatever differs from the colour of the photo's edges, so it suits a thing on a plain table
  or sheet (the red photo); on a photo the thing fills, it cuts the wrong part. The real model is the one to judge.
- **No Cut out · As taken switch** on the item page and no Adjust yet: both are V4b. A turned-off cutout is kept but
  not shown.
- **Items** is still rows of thumbnails (U4's tiles aren't built), so it shows no cutouts.
- **Not covered:** a real phone, many photos queued at once on the real model, the cloud (the migration is local until
  Ethan's yes).

# V4b: the look (no migration)

**Setup.** Local stack, backend and frontend as in the sections above; fakes are fine. Seed a few things with
photos (the fake worker and `--fake` cutouts give them cutouts). Phone width: a 390 px window or the device toolbar.

## Steps

1. **Just added.** Items: under the search line a "Just added" row of the eight newest things, each with "Today",
   "Yesterday" or a date like "Dec 3"; it scrolls sideways. Type in the search: the row goes. Clear it: it returns.
2. **Grows.** Tap a tile in Just added: it grows into the item page's photo frame (a third of a second). Back: it
   shrinks to the same tile and the list is where you left it. The same from an Items row's thumbnail and from a
   collection's tile into its cover band.
3. **Press.** Hold a tile down: it shrinks a little (to 97%) and springs back on release.
4. **Slides.** On a thing with several photos: swipe the photo sideways (a phone) or use the arrows or the left and
   right arrow keys (a laptop). The tag says "Main photo · 1 of 8", then "Photo 3 of 8"; the dots and the thumbnail
   row follow, the row scrolling to keep the current one in view. Tap a thumbnail: the frame goes there. Turn and Full
   screen act on the photo you are on.
5. **Cut out · As taken.** Top right of the frame, on a photo with a cutout: switch to As taken and back. It only
   changes this view; leave the page and return, and it is back to Cut out.
6. **The wash.** Behind the top of the item page, a soft glow in the thing's tint, fading out about 560 px down.
7. **Cover band.** Open a collection: a band at the top (150 px, 220 on a laptop) with the uploaded cover, or the cover
   things side by side, each whole. A collection without a cover has the tint band.
8. **Wording.** A collection tile says "15 things"; its page's stat row says "Collections inside".
9. **Adjust.** Edit a thing, Adjust under a photo: a 4:5 preview as the tile will show it. Drag to move, pinch (a
   phone) or the slider or mouse wheel (a laptop) to zoom, Cut out · As taken to frame each, Reset, Done. Save: the
   tile and the item page frame show it. Cancel instead of Save: nothing changed.
10. **Reduced motion.** With the system's reduce-motion setting on, the grows, the press and the slide cross-fades
    are plain changes.

## Known rough edges

- Pinch was not tried with real fingers (the walk had a mouse); the maths is tested.
- A browser without View Transitions (older Firefox) simply changes page, as with reduced motion.
- The grow waits up to 1.2 s for the target to appear, then gives up and changes page plainly.
- The cover band shows each thing whole and unframed; Adjust's framing shows on tiles and the item page, not the band.

# V4c: items as tiles everywhere (no migration)

About two minutes, on the V4a setup (local Supabase, the fake cutout worker `python -m app.cutouts --fake --once`; no cost).
Needs a few things with photos, some cut out, one with the Cut out switch off, one with no photo, and one given at an
occasion with thank-yous on.

## Steps

1. **Items as tiles.** Open Items: under each heading the things are tiles (2 across on a phone, 5 on a laptop), not rows.
   A cut-out thing shows the object on its soft colour; the one with Cut out off shows its photo; the one with no photo
   shows its name on the tint. Each tile's grey line is its category (left out when grouped by Category), its condition
   and "Sealed".
2. **Peeks.** Fold all: each heading shows three small pictures at its right, cut out where they have cutouts.
3. **Open and Back.** Tap a tile: it grows into the item page; Back shrinks into the same tile, the list where it was.
4. **Small pictures elsewhere.** An occasion's thank-yous, New collection's Pick things, a collection's Change the cover
   photos › Choose things, and New set › Make your own › a piece's tick box: each row's thumbnail shows the cutout.
5. **Photo strips stay photos.** On the item page and in Edit the thumbnails are the photos as taken.
6. **/kit** shows the thumbnail with a cutout (default, zoomed, a broken one falling back to the photo, 30 px) and a
   cutout tile.

## Known rough edges

- A cutout framed in Adjust sits about 7% lower in a thumbnail than on its tile (a thumbnail has no name to leave room for).
- A tile whose photo link ran out (after an hour) asks for it again, at most every five minutes; thumbnails show the tint.
