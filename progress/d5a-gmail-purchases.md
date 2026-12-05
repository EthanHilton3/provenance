## D5a: purchases since 2020 gathered from email (done; doubtful orders answered)

A data session: no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Email read, read only:** order confirmations, receipts and shipping or delivery emails, 2020 to 2026. A stretch of
  about 21 months with no purchases of mine was skipped.
- **One row per item** in a private file under `demo-data/` (gitignored): dates, item, order number, a guessed category,
  status and the source email. A second file lists what was left out and why. Returns and cancellations are marked.
- **My answers applied:** gifts taken out, kept and returned items corrected, digital games added (free ones too).
- **Supplies check:** candidates shown to me first; only the ones I agreed to were moved to the left-out file.
- **Sales marked:** a bought row says "some sold" only where a sale email names the same product. A third private file
  lists every sale email found, matched or not.
- **Doubtful orders walked through one at a time.** What I have is marked delivered with a note saying it rests on my
  answer. What was for someone else, is gone, or is only supplies moved to the left-out file.

### Decided here (tell me if you want it the other way)

- **An auction site's "... sold for ..., but there's more!" emails are not sales.** They are about listings I looked at.
- **Where two orders bought the same product, both rows carry the sale**, because the email cannot say which.
- **A single card is not matched to a sealed product it may have come from.**
- **A field no email shows is left blank**, including order date and price where there was no confirmation email.
- **Something I confirmed as mine but have lost stays in the list**, noted as lost, unless I said to leave it out.
- **An item I confirmed has no delivery date** where no email shows one.

### Checks

- Every category is in the category tree, and every row has an order number and a source.
- No row falls in the skipped stretch. Nothing under `demo-data/` shows in `git status`.
- No code changed, so no tests, browser walk of the app or review.
- Paid runs: none.

### Not checked, and not done

- Many shipping emails name no item or price; those rows are placeholders or have blanks.
- Console store digital purchases are not in this list; another session logs that account separately.
- The rows are not yet merged with the order files from the other sessions, or turned into an import manifest.
- Rows with no item name could not be checked for supplies.
- My own account at one online store, which sends me order emails, has not been read directly.

### For Ethan to check

1. `demo-data/gmail-orders.csv`: the rows marked "some sold", and the rows whose buyer is a family account.
2. `demo-data/gmail-excluded.csv`: anything left out that belongs in the collection.

**Model:** Claude Sonnet 5.5. **Hours:** 2.5. **OpenAI spend:** $0.
