## V5: photo editing and press and hold (done)

Branch `v5-photos-hold`, from main at 6218d57. Plan session (mockups and the spec, no app code). Migration: none.
Intake prompt: unchanged.

### What was built

- **A private design canvas** owned by Ethan and not shared, "Provenance: photo editing and press and hold":
  <https://claude.ai/artifact/X6QDaGmCCxKtBUxoAHvRGK>. Nine boards in two rows:
  1. **Editing an item's photos:** A1 (Edit's photo grid, dragged into order, the first marked Main with a star), A2
     (a sheet per photo), B (a ⋯ menu on each photo), the drag to first place, A3 (a full-screen viewer per photo) and
     A4 (tools popping up under the tapped photo).
  2. **Press and hold on tiles:** C (hold and slide to select several, with a bottom bar), C on a laptop, and D (hold
     for a quick menu).
- **[docs/VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md), changed 2026-12-09 (later):** §1's V5 table; §6.4's
  Choosing and Adjust point at the viewer; a new §6.5 (Edit's photo grid, dragging, the viewer) and §6.6 (the hold, the
  quick menu, selecting); §7 A collection (press and hold) and the item page (no Make main on the thumbnails; Turn and
  Edit's photos through the viewer); §8 (the drag, the viewer, the hold); §9 (what was rejected). No token changes.
- **[docs/DESIGN.md](../docs/DESIGN.md) build plan:** V5a (the photo grid and viewer, a migration for the order) and
  V5b (press and hold), unticked.

How the rounds went:

1. **First boards** (A1, A2, B, the drag, C, D, C on a laptop). Ethan: no Delete on a collection's page, only move or
   remove; torn between A and B.
2. **A over B** (a clean grid, the photo as the tap target, room to see a change); Delete taken off C and D.
3. **A2 looked clunky** (four kinds of control under a big heading), so A3 (full-screen, round tools) and A4 (a popover
   under the photo) were added. Ethan picked **A3**, and **both C and D** "since they are for different occasions".

### Decided here (tell me if you want it the other way)

- **C and D share one gesture by what the finger does next:** hold and let go opens the menu, hold and slide starts
  selecting (as iPhone Photos does). The menu also has **Select several**.
- **The item page loses Make main;** the main photo is set only by the order in Edit (and the viewer's star), so there
  is one way to do it.
- **Changes in the viewer are saved with Edit's Save,** like the rest of Edit, except Delete, which asks first and
  deletes at once, as Edit's Delete does today.
- **Removing a collection inside from its parent** moves it out to where the parent sits (top level, or the parent's
  parent). Deleting a collection stays in that collection's own More menu.
- **The hold only works on a collection's page** (its things and collections inside), as asked; not on Items, the
  Collections home, or a shared link. It can spread later.
- **The Main star is gold (`#F5C451`),** as on the boards Ethan picked: a photo overlay colour like the overlay
  blacks in §2.1, not a new token.
- **Hold timing:** 450 ms and 10 px for tiles, 250 ms for photos in Edit (a quicker lift, since a hold there only
  ever lifts).
- **The build is two sessions:** V5a (photos, with a migration: an owner-checked function saving an item's whole photo
  order at once; today there is only "make main") then V5b (the hold; moving several at once may need one new
  endpoint). About 2.5 to 3.5 h together.

### Checks

- The boards were checked by measurement (no overflow at 390 × 844 and 1280 × 800); Ethan looked at them on the canvas.
- Paid runs: none. OpenAI $0.

### Not checked, and not done

- No app code. Keyboard reordering, screen-reader wording and the laptop viewer are in the spec, not on the boards.
- Open for Ethan: whether a collection inside can be deleted from its parent's page (left out for now).

### For Ethan to check

1. Read VISUAL_DIRECTION §1's V5 table, §6.5 and §6.6: they say what you picked.
2. Run V5a, then V5b, not alongside batch run D (they share the local database).

**Model:** Opus. **Hours:** 0.25 (14:58 to 15:05 on Dec 9; the mockups started at 14:44, inside V4 check's logged time,
which isn't counted twice). **OpenAI spend:** $0.
