## D1 (part 4): order history matched to the demo items (done; the review answers are not merged yet)

A data session: no branch of its own, no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Order history read, read only:** an online store's order list and order detail pages, 2020 to 2026, in the browser.
  A stretch of about 21 months with no purchases of mine was skipped.
- **Matches recorded** in the private notes (`demo-photos/`, gitignored): price listed, price paid (shares of tax and
  discounts marked as computed), order date, delivery date where a page showed one, order number, seller and edition.
- **Every order in scope kept** in a private file, not only the matches, with a second file listing the ship-to name of
  each order to review.
- **Dates corrected:** the date an item was acquired had been filled with the order date. It is now the delivery or
  received date, and unknown when no source shows it. The order date has its own line.

### Decided here (tell me if you want it the other way)

- **A match needs the photo to agree on the edition** where two listings share a title.
- **A look-alike listing is a question, not a match.** The one asked about was not the item; its real source is recorded.

### Checks

- `demo-photos/validate_notes.py` reports no errors. Nothing under `demo-photos/` shows in `git status`.
- No code changed, so no tests, browser walk of the app or review.
- Paid runs: none.

### Not checked, and not done

- Most order pages show no delivery date, so most matched items still have no acquired date.
- The answers from the review page are not merged into the notes.
- One gift is left for the photo search to date.

### For Ethan to check

1. The ship-to names in `demo-photos/amazon-names.txt`: any order that is not yours is marked for removal.

**Model:** Claude Sonnet 5.5. **Hours:** 2.25. **OpenAI spend:** $0.
