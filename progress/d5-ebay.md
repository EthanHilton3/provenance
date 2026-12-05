## D5-eBay: purchase and sold history from my eBay account (done)

A data session: no branch of its own, no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Account read, read only,** in a browser I was signed in to. Nothing was bought, listed, messaged or changed.
- **Purchases** in `demo-data/ebay-purchases.csv` (gitignored): one row per item line, 649 lines from 447 orders.
- **Sales** in `demo-data/ebay-sales.csv`: 49 paid orders, 53 item lines, from the payments transaction list.
- **How far back:** purchases reach the day after the account was opened in March 2020, so that is all of them. The
  sold-order pages offer only recent periods; the payments list reaches the earliest sale, in January 2021.
- **The skipped stretch held no purchases.**

### Decided here (tell me if you want it the other way)

- **The purchase file holds the whole history.**
- **The price is the line amount eBay shows now:** shipping and tax included, before order coupons and refunds. Each
  row says its basis.
- **The sales file keeps fees and net** beside the sale price. No bank, card, address or buyer details.
- **A sale is matched only to a purchase of that product.** Single cards likely pulled from a box are marked
  "probably", with the box named, and are not counted against it.
- **Pages were read through their own data requests and page text,** and the files were built from what this session
  had read, with no browser download.

### My answers, and what the account showed

- **Single cards sold:** probably pulled from the boxes the file names. They are marked "probably". I will not be
  importing single cards.
- **The sale with no purchase found** was sold on someone else's behalf. It is marked as not mine.
- **One order is stuck at payment processing** and never shipped; I ordered again the next day, so it is one item.
- **One sale was never paid** and I cancelled it, so nothing shipped.

### Not checked, and not done

- Totals were checked line sums against order totals; order detail pages for purchases were not opened.
- Sales paid outside eBay's payments system would not appear. None showed for 2020 in either source.
- Not merged with the other order files or turned into an import manifest. An import must not count an order twice.
- No code changed, so no tests, browser walk of the app or review. Paid runs: none.

### For Ethan to check

1. `demo-data/ebay-sales.csv`: the rows marked "probably", and the one marked as not mine.
2. `demo-data/ebay-purchases.csv`: the refunded rows and the ones with a note.

**Model:** Claude Sonnet 5.5. **Hours:** 0.5. **OpenAI spend:** $0.
