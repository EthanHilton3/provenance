## V1: concept mockups, three design directions (done: D Showcase, frame 3b, logo shortlist)

Branch `v1-concepts`, from main at 952df95. Builds [Track V](../docs/sister-app/00-SYNTHESIS.md#track-v-the-concept-round)'s
V1 row. Migration: none. Intake prompt: unchanged. No app code changed.

### What was built

- **A private design canvas on claude.ai** ("Provenance V1: three design directions"), owned by Ethan and not
  shared: <https://claude.ai/artifact/Xu9T4dX18zbnpPUqjwbc9R>. One board per direction: A Museum / display case,
  B Collector's binder / trading cards, C Editorial / gallery wall.
- **The same eight screens on every board:** Items as a grid (by category) and as a list (by occasion in A, by person
  in B, by category in C), a hand-picked collection (the Zelda shelf), a set with gaps (Pokémon films 1998 to 2010,
  8 of 13), an item page (the Zelda 40th Anniversary Switch 2) and the Saved moment after a review card, on a phone;
  Items and an item page (Princess Mononoke) on a laptop with the rail.
- **A palette switch and a scheme switch on each board:** Ledger (Provenance's own, 03 §5.3) or Continuity's six
  themes, each in light and dark. Continuity has no light scheme, so light versions of its six were derived for this
  round: the accent desaturated a little and darkened until it passes 4.5:1 on every light surface.
- **Motion:** the Saved moment plays on load and has a Replay button (A: the object drops onto a lit plinth; B: the
  card is dealt; C: the photo fades in under the title). B's limited editions shimmer on hover, and B's item page
  flips between the card's front and back. All of it stops under reduced motion.
- **The frame from report 04 is kept on every board:** tabs Add · Items · Collections, the laptop rail with "Waiting
  for you" and "Your sets", the account initial, actions in thumb reach, Saved with "Next photo" first.
- **Inputs (outside git):** the 26 single-item photos from the intake feasibility folder, cropped to the object, shrunk
  to 900 px and re-encoded from pixels only, so no EXIF, GPS, ICC or XMP survives (checked on every file); a tint per
  photo; `palettes.css` generated with a contrast check. The scripts and files stay in the session scratchpad.

### Decided here (tell me if you want it the other way)

- **One board per direction, with in-board switches,** rather than one frame per screen per theme (7 palettes × 2
  schemes × 8 screens × 3 directions would be 336 frames). Comments can still go on any spot of a board.
- **Gift lines use first names or relationships, never surnames,** even in the private canvas.
- **The set is Pokémon films 1 to 13,** because two of the photographed box sets cover films 4 to 7 and 10 to 13; the
  film list is catalog fact, not an invented detail.
- **The collection's one-line description is written for the mockup** (a collection's description is the user's own
  text); nothing else is invented.
- **Same fonts in all three** (Fraunces and Inter, the family's), so the directions differ in layout and metaphor, not
  type.

### Where it differs from the plan

- The plan's 150+ items "at scale" can't be shown yet: the canvas has the 26 photographed items (D1 adds the rest).
- The two Continuity dark themes fail one pair (faint on chip: Glacier 4.47, Seafoam 4.49); those are Continuity's own
  values, which its check doesn't test on chip. Left as they are.

### Checks

- No code changed, so no tests, browser walk or review were run.
- Photos: 26 written, 0 with metadata (EXIF, GPS, ICC, XMP or comment), checked by reading each output back.
- Contrast: every Ledger pair and every derived light pair passes 4.5:1 (the script fails otherwise).
- Paid runs: none.

### Not checked, and not done

- The canvas was not opened or screenshotted after publishing (the design type asks not to verify unless asked).
  Layout faults, if any, get fixed in V2.
- Real phone, real motion timing on a phone, and the light Continuity variants against Continuity's own check script.
- Edit as a sheet or a page is not mocked (decided after the mockups, U3).

### For Ethan to check

1. Open the canvas, press Play on each board, try the palette and scheme chips and B's Flip, and press Replay on Saved.
2. Comment on what you like and dislike, and answer the "What to decide" note: direction (or a mix), themes, home tab,
   edit as sheet or page, wordmark.

### Round 2 (same day, on Ethan's first comments)

Ethan's comments: B's set (owned pieces show their photo, missing ones their number and name, no empty space) and
B's framed item page, but not cards that flip; A's and C's big photos and the way they show the facts; C's set puts
too little weight on the photo; A's "Room 1 · 4" read as "rooms 1 to 4"; the three felt too alike.

- **Three new directions on a "Round 2" page** (round 1 kept on its own page, A's label now "4 pieces"):
  - **D. Showcase:** the mix of what Ethan liked. Photos fill each tile edge to edge with the name and facts on them;
    B's set slots; B's framed item page with the facts under the frame instead of on a back.
  - **E. Tag and ledger:** paper, prints with numbered archive tags, typed index-card facts (IBM Plex Mono), a
    ledger list, "Got it" stamps and labelled "Wanted" gaps; Saved stamps "Accessioned". Starts in light.
  - **F. Poster:** a block of each item's own colour (darkened until white text passes 4.5:1), heavy Inter, big
    numbers, stickers, a bingo-board set and a burst on Saved. No serif.
- **Several photos per item, one main:** Ocarina of Time shows three real photos (front, back from the barcode test,
  and the uncropped original); tapping switches them, and D's "Make main" reorders them. The schema already allows
  this (`photos.position`, the first is shown); only the UI is new. The laptop item page uses the Pokémon
  Collector's Set (front and back) and shows which films of the set it holds.
- Back photos were stripped and checked the same way (4 files, no metadata).

Decided here: E adds a monospace font (IBM Plex Mono) for typed facts, beyond the family's Inter and Fraunces; only
E uses it. F drops the serif entirely, on purpose, as the far end of the range.

### Round 3 (2026-12-03): D chosen; its item frame and the logo

Ethan likes D most, but is unsure about the coloured frame around the main photo on the item page (D has no other
flat colour). Added a page with two boards:

- **D's item frame, four ways:** the colour glow (round 2), a neutral mat (recommended), the photo blurred behind
  it, and edge to edge like the grid tiles. Same page otherwise; photos and palettes switch in Play.
- **Six logo concepts:** the current archive tag, the tag with a P (recommended), a seal, lineage (a P drawn as a
  line of owners), photo corners, and an object on display. Each is shown large, as an app icon, at 32 and 16 px and
  beside the wordmark, on dark and light, in the theme's accent.

### Round 4 (2026-12-03): busy photos, and the logo again

- **Frame board:** an item picker (the Spider-Man popcorn tin, Dragon Ball Z, Monopoly: Avatar, Sagrada, Ocarina of
  Time) shows how option 3 gets busy behind a busy photo. Option 1 is replaced by **3b, Continuity's own recipe**
  (`ArtTint.vue`: blurred 48 px, at 55%, fading into the page), recommended: colour without shapes, and the sisters match.
- **Logo, round 2:** four marks drawn like Continuity's lantern (one object on the 64 grid, three tones, no thin
  lines, a simpler version for 32 and 16 px): A bell jar (recommended, the lantern's pair), B prize rosette, C the
  P as a tag, D keepsake box. Each sits beside the lantern in a rail row. Guidance from a short web search: the squint
  test, bold shapes, one focal object, depth from layered plain shapes, a simplified small version.

### Round 5 (2026-12-03): frame 3b chosen; more keepers for the logo

- **Frame:** Ethan picked **3b** (Continuity's blurred-far recipe) for D's item page.
- **Logo, round 3:** Ethan likes the bell jar and suggested a scroll (a record of the collection). The new board shows
  the bell jar with four things under the glass (a gem, a P, a vase, a sparkle), then eight more marks drawn the same
  way (one object, the 64 grid, three tones, a small version for 32 and 16 px, each beside the lantern): a scroll, a
  locket, a curio cabinet, a card-catalog drawer, a snow globe, a pocket watch, a specimen jar and a gem.
- **Logo shortlist (Ethan, Dec 3):** the bell jar with a gem inside, or with a sparkle. The final pick and its
  wordmark lockup go to V2.

**Model:** Claude Opus 5.5. **Hours:** 1.0 in all (Ethan's figure). **OpenAI spend:** $0.
