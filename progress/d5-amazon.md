## D5-Amazon: purchases and gift notes from my own online store account (done; answers applied)

A data session: no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Order history read, read only,** in a browser I was signed in to. Nothing was bought, returned or changed. The
  account was opened in 2026, so that year is all of it. Digital orders: none. The archived link showed only the normal
  list. A robot check appeared once; I answered it myself.
- **One row per item** in `demo-data/amazon-own-orders.csv` (gitignored): order date, delivery date, item, quantity,
  price, order number, category, status and ship-to name, plus whether I would collect it and a note. 55 rows from 36
  orders. No addresses or payment details.
- **Gift registry read, read only,** which I asked for partway through: its item list and its thank-you list.
- **Gift notes recorded** in a second private file, `demo-data/amazon-registry-gifts.csv`: 129 entries with date,
  giver, the message, item and whether it was a gift, a contribution, or my own purchase from the registry. Where
  contributions went toward something I then bought, that order row names the contributors.
- **Matched by order number.** Against the earlier store read from another account: no order in common. Against the
  email list: 27 of the 36 orders were in it; the other 9 were in the email pass's left-out file. 26 of the 28 unnamed
  email rows on these orders now have a name, and 4 of 5 cut-off names are complete. The earlier files were not edited.

### Decided here (tell me if you want it the other way)

- **Prices are before tax.** Where a discount covered several items, the list price is kept and the discount is not
  split; the row says so. Gift card and points payments count as paid.
- **Every order line is in the order file,** including what I would not collect, marked with the reason.
- **The registry gifts have their own file,** because they are not my orders.
- **A cancelled line has no price paid;** its listed price is in the note.
- **A status or delivery date the page does not show is left blank.**

### My answers

- Items shipped to other people are not mine to collect, unless they came off my registry. None did.
- Registry gifts and the notes givers wrote are recorded, returned ones included.
- I said which gifts I returned and which one I sold a copy of; they are marked in the gift file. Gifts a buyer
  returned before giving, which I never received, are marked returned too.
- Where I returned a damaged gift and ordered a new copy, the new copy still names the giver and carries the gift note.
- Gifts given outside the registry are for me to note later; they are not part of this session.
- The rows that were waiting on me are answered: each is now counted or not.

### Not checked, and not done

- **The thank-you list marks no gift as returned,** so returns rest on my memory. No other returns page was read.
- Gifts have no category yet, and nothing is turned into an import manifest. An import must not count a gift I also
  ordered, or an order already in the email list, twice.
- Long item names in the gift file are cut short.
- PROGRESS.md was not changed: this session was limited to the log and this record.
- No code changed, so no tests, browser walk of the app or review. Paid runs: none.

### For Ethan to check

1. `demo-data/amazon-registry-gifts.csv`: the rows whose `returned` column says yes.

**Model:** Claude Sonnet 5.5. **Hours:** 0.75. **OpenAI spend:** $0.
