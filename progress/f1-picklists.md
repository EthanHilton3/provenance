## F1: pick-list values, set numbers and shelf kinds (merged, waits for Ethan's check)

Branch `f1-picklists`, from main at fffb820. Builds [S13_FIXES_PLAN](../docs/S13_FIXES_PLAN.md) F1 (EVALUATION fixes 1, 7, 4).
Migration: none. Intake prompt: unversioned (counted as v1) to v2. The eval re-run is F3.
Commits 6566911, 4ccd232, 7f34ae2, [PR #14](https://github.com/EthanHilton3/provenance/pull/14).

### What was built

- **Pick-lists take only their options** (`optionFor`, `place`, `cardToDraft` in `frontend/src/lib/intake.js`): a value
  is the option it is, else the one option it holds ("Nintendo GameCube game disc" is GameCube). Otherwise the field
  stays empty and marked, and the words are kept as an `<key>_as_written` other detail, which is never shared.
- **Set number:** a building set's number goes to `set_number`, whether the model put it in the edition or an attribute.
- **Shelf kinds:** `kitchen appliance`, `kitchenware`, `furniture` (`KINDS` in `backend/app/ai.py`, `KIND_CATEGORY`).
- **Prompt:** lists the platform and format spellings, read from the built-in categories (`pick_lists`); asks for a set
  number and packaging as attributes. `PROMPT_VERSION = 2`, stored in each job's usage (`worker.add_usage` keeps it).
- **Fakes:** the game's platform is wordy, the film's format matches nothing, the shelf has a seventh item (a toaster).

### Decided here (tell me if you want it the other way)

- **A short list of other spellings** (`ALSO_WRITTEN`). Without it "4K Ultra HD Blu-ray" holds only "Blu-ray",
  "PlayStation 2" holds "PlayStation" and "Super NES" holds "NES", so the plan's rule would have shared the wrong one.
- **Joined values choose nothing:** "4K UHD / Blu-ray", "Blu-ray + DVD", "PlayStation 4/5" give a question. A combo
  written as one name ("4K UHD Blu-ray") is 4K UHD.
- **A part saying "no" or "not" is ignored** ("Steelbook; disc format not visible" is still Steelbook).
- **Only format, platform, packaging and product type are found inside a longer value.** The other pick-lists need the
  option exactly ("10 year anniversary" is not a 10" record).
- **Words are kept when they don't land in their own field**, so the Steelbook case also keeps "Format as written".
  Ethan, 2026-12-02: drop it once the field has a value (`cleanForSave` in `lib/fields.js`; kept while empty).
- **A bare year in a building set's edition stays an edition**; "Set 2024" would be a set number.
- **The shelf prompt no longer says "ignore furniture"**, only the furniture the things sit on, or the new furniture
  kind could never be used.
- **Shelf row marks name their field** ("Check platform"), not always "Check edition".
- **Barcode prefill matches options exactly**, so a release's own format is never cut down.

### Where it differs from the plan

- The plan's risk note says the longest matching option wins. That is applied only where one match sits inside another
  (Switch 2 over Switch); two separate options choose nothing, as default 3 says ("exactly one").
- Server changes are `ai.py` plus two lines in `worker.py` (load `field_template`, keep `prompt_version`), the fakes,
  and one line in `scripts/intake_eval/ablate_categories.py` for the new prompt placeholder.

### Checks

- DB 119 passed, backend 236 passed and 14 skipped (live tests), frontend 93 passed; `npm run build` passes.
- Browser walk: local Supabase, fake model, fake TMDB, fake embeddings, desktop width, dark. Game card (Switch from
  "Nintendo Switch game card"), film card (Steelbook, empty marked Format, one-tap Blu-ray, shared as Blu-ray with
  Steelbook), second film card offered the existing release, shelf (toaster under Kitchen > Appliances).
- A building-set card was checked against the real category fields by script, not in the browser.
- After the review fixes the film and shelf cards were walked again, not the game card. Dropping "as written" on save
  came after both walks: unit test only.
- Paid runs: none.

### Review (`/code-review` high): 8 findings, 8 fixed

1. **Important:** an "item number" attribute could beat the real "set number". Fixed; tested.
2. **Important:** "not 4K UHD", "no steelbook or slipcover" filled the option ruled out. Fixed; tested.
3. **Important:** "4K UHD / Blu-ray", "PlayStation VR" chose one. Fixed; tested.
4. **Important:** words could vanish when only another field matched. Fixed; tested.
5. **Important:** numbers in an edition filled record size or speed. Fixed; tested.
6. **Important:** a year in a set's edition became its set number. Fixed; tested.
7. (Nit) barcode prefill could shorten a release's format. Fixed; tested.
8. (Nit) shelf marks said "Check edition" for any field. Fixed; tested.

The fixes were not reviewed a second time.

### Not checked, and not done

- The real model with the new prompt (F3), a real phone, real catalogs, light mode, the cloud.
- The server still accepts any text in a pick-list field (the plan's scope: page logic only).
- Manually typed items and rows already saved are unchanged.
- Discs sold with two formats (4K with Blu-ray, Blu-ray with DVD) can't be recorded as both; Ethan wants that.

### For Ethan to check

1. After F3, look at its game and disc cards: platform and format should be filled or marked, never wordy.
2. With the real model, photograph a LEGO box: Set number is filled.
3. Before F3: the eval harness refuses a local shared catalog holding other releases (there are some from earlier
   sessions); `npx supabase db reset` clears it and wipes local data.

**Model:** Sonnet. **Hours:** 1.25 (session timestamps, one 34-minute pause removed; includes the questions, plan notes and PR). **OpenAI spend:** $0.
