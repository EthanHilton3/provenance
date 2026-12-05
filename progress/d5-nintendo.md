## D5-Nintendo: purchases from the Nintendo account history (done; open questions for me)

A data session: no branch of its own, no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Account history read, read only:** the store's order history (digital and physical) and the eShop purchase history,
  in a browser I was signed in to. Nothing was bought, redeemed or changed.
- **One row per item** in `demo-data/nintendo-orders.csv` (gitignored), same columns as the email file: 94 rows from 74
  store orders and one redeemed eShop product. Add-ons and apps are flagged in the notes.
- **Checked against the page:** order count, summed totals and a checksum of the digital names agree. Every physical
  order also appears in the email file, and the other way round. Every category is in the category tree.
- **The skipped stretch held nothing,** physical or digital, so there was nothing to ask about it.

### Decided here (tell me if you want it the other way)

- **Digital orders and add-ons are filed under Video Games > Games,** as in the email file, with the add-on flag.
- **Where the account page shows no line price or no item name, the email receipt fills it,** and the row says so.
- **A price neither shows is left blank,** except two I approved filling by subtraction, marked as calculated.
- **Free downloads are included.** So is the redeemed product, which only the eShop history lists.
- **A digital row has no status or delivery date,** because the pages show neither.

### My answers

- Nothing from Nintendo before the first listed order is missing, as far as I know.
- Everything bought from Nintendo is mine.
- Open: whether add-ons, apps and free downloads become items on import.

### Not checked, and not done

- Nothing before mid 2021 is listed. The eShop history reaches back two years only, so older redeemed codes, and any
  purchases on older consoles or another account, would not show.
- Detail pages were opened for the physical orders and a few digital ones, not all of them.
- Not merged with the email file or turned into an import manifest. An import must not count the physical orders twice.
- No code changed, so no tests, browser walk of the app or review. Paid runs: none.

### For Ethan to check

1. `demo-data/nintendo-orders.csv`: the rows with no line price, and the add-on rows.

**Model:** Claude Sonnet 5.5. **Hours:** 0.5. **OpenAI spend:** $0.
