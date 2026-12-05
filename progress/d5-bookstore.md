## D5-bookstore: textbooks from the campus bookstore and My Financial Center (done)

A data session: no branch of its own, no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Campus bookstore account read, read only,** in a browser I was signed in to: purchase history, each order's items, the
  paid invoices and the returns page. Nothing was bought, returned or changed.
- **My Financial Center:** Chrome refused to open the site, so I exported the transaction history myself and attached it.
  Only the course-material lines were used.
- **One row per book** in the campus bookstore file under `demo-data/` (gitignored): date, item, price, order or invoice number,
  bought or rented, source page, pickup date, notes. It holds the 4 mythology books only.
- **The skipped stretch held no book purchases.**

### What the pages showed

- **The mythology books were rentals, not purchases.** The store's invoices say they were not returned and were charged
  out the following spring. I still have them.
- **Neither Discrete Math copy shows a return**, in the store account or in the Financial Center. Neither sale was
  charged to the Financial Center account, so this does not prove no refund was made. It no longer matters here: I do
  not have the book.

### Decided here (tell me if you want it the other way)

- **Everything but the mythology books was taken out of the file**, on my answer below. That includes two rows for a book that
  is not a textbook, and the course notes, course pack, access code and unnamed charges.
- **The status stays "rented"**, as the store records it; the note says I kept them.
- **A price is left blank**, because the rental fees do not say which title each was for.
- **Two columns beyond the ones asked for:** pickup date and notes.
- **PROGRESS.md was not touched**, because the session prompt allowed only the log and this record.

### My answers

- The mythology books are mine and I still have them.
- I no longer have the other textbooks, so they are left out.

### Not checked, and not done

- Purchases at a store register that were not charged to the account would not show.
- The email list still has rows for the math textbook and that other book. That file was not changed, so an import
  should skip the math textbook rows.
- Not turned into an import manifest.
- No code changed, so no tests, browser walk of the app or review. Paid runs: none.

### For Ethan to check

1. The campus bookstore file under `demo-data/`: the four rows.

**Model:** Claude Sonnet 5.5. **Hours:** 0.75. **OpenAI spend:** $0.
