## D1 (part 3): the demo photos, and turning photos added to U3 (done; the import waits for P1 and F5)

Branch `plan-photo-view`, from main. Walks the [coverage list](../docs/sister-app/05-coverage-list.md) with Ethan and
plans three photo features for U3. Migration: none. Intake prompt: unchanged. No app code.

### What was done

- **Coverage list walked in batches:** 40 lines shot, 8 skipped (model kit, power tool, yarn and art supplies, camera,
  and four optional close-ups covered by other shots). Ethan also shot extras (every amiibo and every special edition).
- **Photos off the phone:** a USB cable that carried no data was the blocker; with a data cable, File Explorer copied
  the month's folder (the Windows Photos app did not see the phone). The Live Photo videos (`.MOV`) and edit files
  (`.AAE`) were deleted from the copy.
- **Sorted, in `demo-photos/` (gitignored):** 392 photos into 64 item folders and `_review/` (not items, maybe items,
  private checks, and originals replaced by Ethan's turned copies). One photo's shipping label had the name, order number
  and QR code blurred, keeping the store and date.
- **Plan:** U3 gains a Turn button for this view only, full screen, and turning a photo for good in Edit
  ([VISUAL_DIRECTION, the item page](../docs/VISUAL_DIRECTION.md#the-item-page-9-one-for-every-list)); U3 3.5 to 4.25 h.

### Decided here (tell me if you want it the other way)

- **A turned photo stores the turn (0, 90, 180, 270) with the photo, and the file is never rewritten,** so a turn can be
  undone; that needs a migration, which U3 designs and reviews.
- **The Mario Kart shell pillow is filed as a cushion** (its tag says decorative pillow; the tree's Plush excludes throw
  pillows). Ethan agreed.
- **The wok, its lid and its utensils are three items** that will share a collection (Ethan's call).

### Checks

- No code changed, so no tests, browser walk or review. `git check-ignore` confirms `demo-photos/` is ignored.
- Paid runs: none.

### For Ethan to check

1. Empty `demo-photos/_review/` (delete what isn't wanted, move any maybe-item into its folder).
2. Write `demo-photos/notes.txt`: per folder, how and about when it came, from whom, condition.

**Model:** Claude Sonnet 5.5, then Opus 5.5. **Hours:** 3.0, given by Ethan. The photos' capture times and the transfer and sorting add up to about 4.25 h,
but part of that ran alongside another Provenance session, so Ethan set it lower to avoid counting it twice. **OpenAI spend:** $0.
