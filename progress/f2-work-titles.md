## F2: shared works from cleaned titles, and the format rewrite (built, waits for Ethan's check)

Branch `f2-work-titles`, from main at d069d28. Builds [S13_FIXES_PLAN](../docs/S13_FIXES_PLAN.md) F2 and its 2026-12-02
note (EVALUATION fix 2, and the "strip set words" half of fix 3).
Migration: none. Intake prompt: unchanged (v2).
Commit 6828724, [PR #16](https://github.com/EthanHilton3/provenance/pull/16).

### What was built

- **A new shared work takes a cleaned title** (`work_title` in `backend/app/catalog.py`, used by `create_release`):
  console, format, edition, set and distributor words come off the end, by kind. Nothing left means no work. Because it
  is on the server, the importer and any other client get it too. A catalog pick is unchanged.
- **The card says what will be shared:** "Shared as a new title: …" under the share box when no catalog entry will be
  linked, from `POST /api/releases/work-title` (reads and writes nothing).
- **The loose catalog search** also drops set and distributor words for films and shows (`loosen`).
- **A game's search text follows a corrected name** (`catalogQuery`): games have no search box, so this is the only way
  to fix a wrong title before sharing it.
- **Format spellings match whole words** (`norm_format` in `backend/app/embeddings.py`): HD DVD, Game Boy Color, Sega CD
  and Mass market come out unchanged, as does every listed option (tested against `category_tree.json`).
- **Fakes:** the game card's search text now ends in "Nintendo Switch".

### Decided here (tell me if you want it the other way)

- **The shared title has its own cleaner, which only peels the end.** The plan said to use `loosen()`, but it removes
  words anywhere, so "Mario Kart 8 Deluxe", "Mario Kart Wii" and "(500) Days of Summer" would have been shared wrong.
- **Games keep set and format words** ("Halo: The Master Chief Collection", "Sonic CD"). Books keep set words.
- **Left on a game title:** bare "Wii", "Wii U", "Genesis", "Saturn", "PC", and "Switch" without a dash or comma before
  it, because game names end in them. "Nintendo Wii", "Nintendo Switch" and "- Switch" come off.
- **"Deluxe", "Ultimate" and the like come off only as "… Edition".**
- **A dry call for the card's line, not a copy of the cleaner in the page:** one implementation can't drift.
- **Test strings are stand-ins with the shapes of S13's five.** The real five were run locally and all come out clean.
- **`TEXT_VERSION` stays v1:** the text embedded changes only for formats that were being saved wrong.
- **D2's check** is a line in [02 "Local and cloud"](../docs/sister-app/02-demo-account-and-data.md#local-and-cloud).

### Checks

- DB 119 passed, backend 351 passed and 14 skipped (live tests), frontend 95 passed (2 new); `npm run build` passes.
- Browser walk: local Supabase, fake model, fake TMDB, fake embeddings, desktop width, dark. Game card (line shows the
  title without the console, follows a corrected name, saved so); film card (no line with a match preselected; "None of
  these" with a wordy search shows and saves "Spirited Away"); a catalog pick saved the TMDB work. The throwaway user
  and everything it made were removed afterwards.
- The walk came before the review fixes, which change only the cleaner and the format spellings: unit tests only.
- Paid runs: none.

### Review (`/code-review` high): 7 findings, 5 fixed

1. **Important:** "… GameCube game disc" and "… Switch game card" stayed on a game title. Fixed; tested.
2. **Important:** "The Complete 8-Film Collection" left "The Complete". Fixed; tested.
3. **Important:** "DVD and Blu-ray" left "and"; "+ Digital" stopped all cleaning. Fixed; tested.
4. **Important:** "Kill Switch" became "Kill". Fixed; tested.
5. (Nit) "DVDs", "2xLP", "4KUHD", "Switch2" were no longer normalized. Fixed; tested.
6. (Nit, not fixed) "Vinyl" (the show) or "The Collection" (the film) as a new title gives no work. The plan accepts an
   empty result, the card says so, and TMDB would normally match them.
7. (Nit, not fixed) A renamed game loses the AI's year. Keeping it could put another game's year on a corrected one.

The fixes were not reviewed a second time.

### Not checked, and not done

- The real model's search text, real TMDB and Open Library, a real phone, light mode, the cloud.
- The release's own title is still the item's name, set words and all; only the work's title is cleaned.
- A catalog work and a hand-made one with the same title are separate works (no merge tool).
- Words the lists don't have (other distributors, other set wording) stay on the title; the card shows it before saving.
- Rows already shared locally are unchanged.

### For Ethan to check

1. Review a game card: under the share box, "Shared as a new title:" shows the game without its console. Change the name
   and the line follows.
2. Before D1's local import: `npx supabase db reset` (wipes local data). The local shared catalog still holds 8 releases
   and 8 works from earlier sessions, made before F1 and F2.

**Model:** Sonnet. **Hours:** 0.5 (Ethan's figure; session timestamps came to 33 minutes with the commits and PR). **OpenAI spend:** $0.
