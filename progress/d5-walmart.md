## D5-Walmart: purchases from my Walmart account history (done; 2021 orders still for me to check)

A data session: no branch of its own for app code. Migration: none. Intake prompt: unchanged.

### What was done

- **Account history read, read only,** in a browser I was signed in to. Nothing was bought, returned, cancelled or
  changed. No robot check appeared.
- **One row per item line** in `demo-data/walmart-orders.csv` (gitignored): order date, delivery or pickup date, item,
  quantity, price, order number, category, status, recipient name, online or in store, and a note. 25 rows from 14
  orders, online and in store. No addresses or payment details.
- **Checked:** the account lists 31 non-fuel orders, and on every one the item lines add up to Walmart's subtotal.
  Every category is in the category tree.
- **Matched by order number to the email files:** 10 of the 14 orders were already in the email list and 4 are new.
  The account names items the emails cut off or did not name, shows deliveries the emails had not reached yet, and
  shows one order the email list had as ordered was cancelled. Two orders the email pass left out as groceries also
  held something worth keeping. The email files were not edited.

### What the account could not show

- **Only the past 3 years are listed,** and this account's oldest order is from mid 2026. Nothing from 2020 to 2022 is
  there, and an old order opened by its number says the page could not be found.
- **So none of the 2021 orders not marked delivered could be confirmed.** There are 10 of them. They keep their status.
- **No order under the family member's name I asked about** is on this account or in the email files.

### Decided here (tell me if you want it the other way)

- **The price is the line total before tax and fees,** and each priced row says so.
- **A cancelled line has no price paid;** its listed price is in the note.
- **A substituted line records what arrived,** not what was ordered.
- **A line the page still shows as in transit keeps that status.**
- **Home items I keep count; things I use up do not.**

### My answers

- Food and other consumables are left out, as in the email pass. Fuel is left out too.
- I have a second Walmart account. I chose to skip it.
- No need to follow up on the family member's name.
- I picked up the photo prints but will not log photo prints, so their rows are removed.
- The judgement calls on which home items to keep are right.

### Not checked, and not done

- The second account was not read.
- Fuel purchases were not opened.
- Not merged with the other order files or turned into an import manifest. An import must not count an order twice.
- PROGRESS.md was not changed: this session was limited to the log and this record.
- No code changed, so no tests, browser walk of the app or review. Paid runs: none.

### For Ethan to check

1. `demo-data/walmart-orders.csv`: the rows marked shipped or returned.
2. The 2021 orders not marked delivered in `demo-data/gmail-orders.csv`: which of those things you actually have.

**Model:** Claude Sonnet 5.5. **Hours:** 0.5. **OpenAI spend:** $0.
