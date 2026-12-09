## F7: a box set's films, right at intake (built, waits for Ethan's check)

Branch `f7-set-films`, from `plan-batch-b2` at 2a5c35b (batch run B2, part 1; stacked on batch B's branches, not merged
yet). Builds [BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) "F7: a box set's films, right at intake" (Ethan's option B).
Migration: none. Intake prompt: unchanged (v4).
Commit: see the branch (one commit). PR: none yet.

### What was built

- **The films come from the box.** The card schema already had `bundle_contents` (what the model reads off the box).
  `filmTitles()` (`frontend/src/lib/catalog.js`) keeps the lines that name films, in the box's order, and drops extras
  ("4 Blu-ray discs", "booklet", "Season 1", "Theatrical Cut"): a line with at least one extras word (disc, format,
  booklet, season, cut, featurette...) and nothing but those, numbers and filler is not a film; "300" or "The Box" is. The review card passes them to the catalog box (`IntakeCard.vue` -> `CatalogMatch.vue`).
- **A card is a box of films** (`isSetCard()`) when the search looked for sets (the backend's search now says so:
  `sets: true`, from F5's `wants_sets()`), or, for a film, the box lists two films or more. A film-or-show card
  (`screen`) counts only when the search looked for sets; a show never. A box of films never preselects a single film.
- **Picking a TMDB collection ticks only the films the box lists** (`matchParts()`): each film matched to at most one
  line of the box, best pairs first. Titles are compared without accents, case, punctuation, "the", a bracketed year or
  copy words ("Extended Edition", "4K"); a prefix before a colon may be missing ("The Two Towers" for "The Lord of the
  Rings: The Two Towers", "The First Movie" for "Pokémon: The First Movie"), and the box may add a subtitle after a dash.
  Then close enough: at least 0.85 alike by edit distance, and numbers must agree ("Toy Story 2" is never "Toy Story 3").
  A list with no match: nothing is ticked, and the card says "Tick the films in your box, or pick another choice." No
  list at all (the scan page, an empty `bundle_contents`): every film is ticked, as in F5. Tick all and Untick all stay.
  The collection is still never preselected.
- **Films in this box** (`BoxFilms.vue`, new): shown for a box of films when the search found no collection, or when
  "None of these" is picked. Each film the box lists is looked up alone with the same catalog search (one at a time,
  cached, TMDB's own budget; no new provider). A strong match is listed ticked (untickable), with "On the box: ..." when
  TMDB's title differs; a weak one is a question, marked Not sure (the dashed "AI isn't sure" edge and a warn
  `StatusChip`), with its top three films and "Skip: not linked", nothing chosen; nothing found, or the catalog down, is
  said and not linked. **Add a film** looks up one more at the end of the list. A line under it counts the ticked films.
  Save waits until every Not sure line is picked or skipped ("Some films on the box are marked Not sure: pick each one,
  or Skip it.") and every lookup is back.
- **Saving** (`releaseBody()`, `refsPick()`): a box of films with no collection picked sends the ticked films as F5's
  `work: {refs: [...]}` in the box's order (each once, at most 50), one film as `{ref}`, none as `work: null`. F5's
  `link_release_works` rules are unchanged (a release that has films keeps them).
- **"None of these" on a set never makes a work.** The card never sends `work.new` for a box of films (and says "The box's
  own name is not added as a title: only the release and its ticked films."). The backend refuses it too: a new work
  whose title looks for sets (`wants_sets()`, films only) is not made, and `POST /api/releases/work-title` answers null
  for it (`backend/app/releases.py`). The release is still made and shared with no work, and can be given its films
  later (`link_release_works`). A show's "complete series" still makes the show's work; single films keep F2's.
- **Fakes for the walk:** the fake model's yellow photo (F5's trilogy box) now lists its three films; a **purple** photo
  is a "Studio Ghibli 4-Film Collection" with no TMDB collection, listing Spirited Away, "Princess Mononoki" (misread),
  My Neighbor Totoro and Nausicaä, plus its discs and booklet (`backend/app/fake_ai.py`). The fake TMDB has My Neighbor
  Totoro (`backend/app/fake_catalog.py`).

### Decided here (tell me if you want it the other way)

- **No migration.** `create_user_release()` already made a release with no work (S12, a title of nothing but copy
  words); the new DB tests pin that down for a set.
- *(Changed 2026-12-04 by Ethan: no list ticks no film, and the scan page says a photo of the back ticks them;
  [b2-answers](b2-answers.md).)* **With no list from the box at all, picking a collection ticks every film, as F5 did** (the batch lead's decision
  after the review: there is nothing to match against, as on the scan page). With a list and no match, nothing is
  ticked and the card says "Tick the films in your box", as the plan says.
- **With no collection found, the single films the box's name found are not listed;** Films in this box takes their
  place (Add a film finds a single film). The "Search for" box stays, to look for a collection under another name.
- **The one film the box names exactly, its prefix left off, counts as a strong match** in Films in this box ("The Two
  Towers" -> "The Lord of the Rings: The Two Towers"), by the same comparison as the collection's pre-ticks. Two films of
  that exact name (a remake) stay a question; a typo is always a question.
- **A box of films is films only.** A card the AI filed as a show (`tmdb_tv`) never gets Films in this box (a show's box
  lists seasons), and the backend's no-work rule (`set_without_work()`) follows the search's own `wants_sets()`, judging
  a title with series or season words as a film-or-show, so "Breaking Bad Complete Series Box Set" still makes the show's
  work even though the card sends a film-or-show as a film.
- **Extras are told apart by their words** (discs, formats, booklet, art cards, poster, steelbook, season, volume,
  theatrical, extended, cut, featurette...). A line needs one of them to be an extra; numbers and filler ("the", "box",
  "case", "special") alone never make one.
- **Lookups run one at a time,** about one or two TMDB calls per film the first time (cached 30 days), so a 4-film box
  costs up to about 8 calls once. Questions show at most three films.
- **Films in this box keeps its answers** while you switch between the collection and None of these (`KeepAlive`).
- **The added films go at the end;** order is otherwise the box's.

### Where it differs from the plan

- The plan's "(normalised: ... years ... dropped)": only years in brackets are dropped, since "Pokémon: The Movie 2000"
  has a year in its title.
- The plan's "a weak one is a question": the exact-name rule above makes a prefix-less exact title strong in Films in this
  box (the fake TMDB, like the real one, answers "The Two Towers" weakly).

### Checks

After the review fixes: DB 179 passed, backend 552 passed and 15 skipped (2 more new), frontend 217 (5 more new);
`npm run build` passes. The lines below are from before the review.

- DB 179 passed (4 new, `tests/db/test_set_films.py`: a set shared with no work makes no work; it is given its films
  later, in order; a second box with no films is offered the first; an item saved with such a release), no reset needed
  (no migration).
- Backend 550 passed, 15 skipped (21 new, `tests/test_set_films.py`: the search's `sets` flag for a set, a single film,
  the card's hint, no collection and TMDB down; "None of these" on three set titles makes the release and no work; a
  show's complete series and a single film keep their work; a release with no work; the work-title preview; the yellow
  and purple fakes and the other colours; the purple box's films through the fake TMDB (three strong, the typo weak) and
  the yellow box's collection naming the box's films. 1 existing test updated for the new `sets` key).
- Frontend 212 passed (21 new, `src/lib/setFilms.test.js`: matching (exact, punctuation and accents, the prefix, a
  subtitle, a typo, numbers, nothing), the pre-ticks (a 4-film Pokémon box out of 8, the trilogy, one line one film, no
  list), extras, when a card is a set, the box rows (strong, question with three, the exact-name rule, none, down), the
  box's refs and open questions, the save hold and its messages, save with refs / one ref / none, "None of these" on a set,
  a picked collection, a single film unchanged); `npm run build` passes.
- Browser walk (local Supabase, fake worker, fake TMDB, `EMBEDDINGS_FAKE`, a throwaway local user, laptop width): a
  yellow and a purple photo. **Yellow:** the Lord of the Rings Collection first, nothing chosen; picked, its three films
  ticked from the box ("Ticked from what the box lists..."). None of these: Films in this box with the three films ticked,
  each with "On the box: ..." (before the exact-name rule they were three questions; the rule was added from this). Back
  to the collection, Save: "use it?" offered the earlier walks' releases; "No, mine is different" made a new release with
  the three films. **Purple:** no collection, so Films in this box straight away: Spirited Away, My Neighbor Totoro and
  Nausicaä ticked, "Princess Mononoki" Not sure with Princess Mononoke and Skip; the discs and booklet not listed. Save
  was held with the Not sure message; picked Princess Mononoke; Add a film "Castle in the Sky" said not found, not
  linked; "4 films ticked."; saved. Item pages: "In this box · 3 films" and "In this box · 4 films" in the box's order.
  Then at 390 px (a same-origin frame; the window would not resize): a second yellow and purple card, no sideways
  scroll; the yellow with None of these, Untick all ("No film ticked: the release is shared with no films."), Save, "No,
  mine is different": a release with no films, and no new work made by the walk user (checked in the database). No
  console errors, no server errors.
- Paid runs: none. $0 of OpenAI, no TMDB calls (fake TMDB only).

### Review (`/code-review high`, a fresh Opus reviewer): 6 findings, 6 fixed

Each fix has a test that failed before it. After them DB 179 passed, backend 552 passed and 15 skipped, frontend 217,
`npm run build` passes. No migration. Not re-walked in the browser (unit and API tests only).

1. **Important. Fixed.** A title that is not a set's, with two "films" on the box, preselected its strong film; the
   choices were hidden under Films in this box, but the hidden film was saved. A box of films no longer preselects, and
   `releaseBody()` sends the box's films whenever a box is shown and no collection is picked. Test: `review 1: a box of
   films saves its own films, never a single film chosen out of sight`.
2. **Important. Fixed.** "Breaking Bad Complete Series Box Set" on a film-or-show card (sent as a film) lost its work.
   `set_without_work()` judges a title with series words as a film-or-show. Test:
   `test_review_2_a_complete_series_sent_as_a_film_keeps_the_shows_work` (two titles, save and preview).
3. **Important. Fixed.** A show's box on a film-or-show card ("Book One: Water", "Part 1") was taken for a box of films,
   hiding the show. A `screen` card is a box of films only when the search looked for sets. Test: `review 3: a
   film-or-show card is a box of films only when the search looked for sets`.
4. **Fixed.** Films named only by numbers or listed words ("300", "1917", "X", "The Box", "Case 39") were dropped as
   extras, and "Theatrical Cut" or "Behind the Scenes" counted as films. An extra now needs a real extras word. Test:
   `review 4: a film named only by numbers or listed words is still a film; versions and featurettes are extras`.
5. **Fixed.** The part before a dash made the wrong film exact ("Batman - Mask of the Phantasm" -> Batman, 1989), in the
   pre-ticks and in Films in this box. That form now needs three words or more and scores below exact (0.95). Test:
   `review 5: a short name before a dash is not that film`.
6. **Fixed (the batch lead's decision).** With no list from the box at all (the scan page), picking a collection ticked
   nothing; it ticks every film again, as in F5. Test: `review 6: no list from the box at all (the scan page) ticks every
   film, as F5 did`.

### Not checked, and not done

- The real model: whether it fills `bundle_contents` with the films printed on a real box (the schema asks for it; S13
  had box sets with empty lists). No eval run in this batch ($0 cap).
- Live TMDB: how it answers a box's single titles (strong or weak), and the Pokémon boxes against the real collection.
- A real phone (the 390 px check was a frame on the laptop), the cloud (nothing to push: no migration).
- The scan page with a collection (no box list there: every film ticked, as in F5); not walked.
- The walk's second purple card was left waiting on the throwaway local user.

### For Ethan to check

1. On the local app with fakes (DEMO "Box sets from the box (F7)"): a yellow photo, pick the collection: its three films
   ticked; a purple photo: Films in this box, the misread title Not sure; save both and open the items.
2. With the real model and live TMDB (about $0.0003 a photo, a few free TMDB calls): a photo of a real box set's back,
   where the films are printed. Does the card list them, and are the right ones ticked?
3. Say whether the decided-here choices above are right, especially hiding the single films when there is no
   collection.

### Later

- If the real model leaves `bundle_contents` empty for box sets, a prompt change (with the S13 eval re-run, about
  $0.21) to read the back of the box.

**Model:** Opus. **Hours:** 0.75 (batch run B2, agent time 18:13 to 18:47 on 2026-12-03, build, review and fixes). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.5 in the log (was 0.75). 22 minutes ran while Ethan was sorting the demo photos (D1 part 3), so they are split with that row. See [the overlap audit](log-overlap-audit.md).
