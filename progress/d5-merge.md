## D5-merge: one purchase list from every source (file written; family-account orders marked, but for one order)

A data session: no branch of its own, no app code, no git commands. Migration: none. Intake prompt: unchanged.

### What was done

- **Family-account store history converted** from the private text notes into a file under `demo-data/` with the email
  file's columns: 311 item lines from 227 orders. Every order's items add up to its subtotal. Thirty-two
  lines I marked as not mine are left out, so the file holds 279.
- **One merged list,** `demo-data/all-purchases.csv`: 1,550 rows from the store account files, the family file and the
  email file, with the email file's columns plus `sources`, `photo` and `check`. The sales, left-out and gift files are
  not purchases and are not in it.
- **Duplicates:** 662 email rows dropped, matched by store and order number (eBay 593, Amazon 33, Walmart 18,
  Nintendo 18). One eBay row is a known second order number for one purchase. Two Amazon rows named an item of another
  order that shipped in the same box, found by reading those shipment emails (read only). Each dropped row and its reason is
  in `demo-photos/merge-duplicates.csv`.
- **Account rows filled from email** where blank: mostly category and delivery date for eBay.
- **Demo photo folders** noted on 26 rows, from the D1 notes and my answers here. They are not written back into the D1 notes.
- **Script:** `demo-photos/build_purchases.py` rebuilds both outputs and reads my marks. It does not edit a source file.
  The folder is gitignored.

### Decided here (tell me if you want it the other way)

- **Nothing I do not have is deleted.** Returns, cancellations, single cards and items shipped to others stay, with
  `skip:` in `check`. Anything needing my answer says `ask:`.
- **The source files are unchanged,** so the email file's Amazon rows are filled in the merged list only.
- **One email row is kept beside the account rows** of its order: a cancelled item the account page does not show.
- **The gift list stays as it is,** separate. Its lines for my own purchases are all orders already in the account file.
  A purchase partly paid by gift contributions stays a purchase, with its note.
- **Family-file prices** are the line price before tax, as in the other files. Its categories are guessed from titles.
- **Status is blank** where the family history showed neither a delivery nor a refund.
- **Single cards, lots and playsets are told apart by their titles.** That is a guess, so it is a flag and not a removal.
- **A likely new demo match is a question, not a match** (as in D1).
- **A replaced item counts once,** on the order that was paid; the replacement rows say which one that is.
- **A supplies row shown to me in a batch and not claimed back is left out** by my supplies rule.
- **Open questions on a row that is already skipped are left as they are;** they change nothing.
- **One single card my title rules missed** was flagged when it came up.

### My answers

- Go through the family-account orders together and mark them, rather than keeping or dropping them in one step.
- Keep all the orders under the second name unless I say otherwise while going through them.
- Three of the new demo matches are right. One older match I am not sure of, so it stays a question.
- Where a damaged item was replaced, the copy I have is the latest one.
- Some items in 2021 I do not think I got; they stay in the list, flagged to skip.
- For one multi-volume book series I have one copy of each volume; other copies were returns or replacements.
- A few 2022 parts I do not recognise; flagged to skip like the others.
- Things I have lost track of stay in the list but are flagged not to upload.
- Deck sleeves with game artwork are collected, not supplies.
- Some things I keep with a collection came from a job or from friends, so no purchase list will show them. They need adding from photos.
- Under the second name, only the orders I picked are mine.
- Gifts I gave away stay in the list, flagged not to upload.
- Boxes bought to resell are stock, not collection: flagged not to upload.
- I do not care about tracking single cards; that choice was left to the session.
- Game add-ons and free downloads become items; apps do not.
- A replaced book counts once, except the one I have two copies of.
- Some card games bought in 2020 to 2022 were gifts for others.

### Checks

- Rows balance: account rows plus email rows less dropped duplicates equals the merged list.
- Every category is in the category tree, and no row lacks one or an order number.
- No row is left in the skipped stretch.
- No code changed, so no tests, browser walk of the app or review. Paid runs: none.

### Not checked, and not done

- One family-account order is still open, to be settled by the photo review. Its rows say so in `check`.
- The Amazon account session's record was not there to read when this ran. Its two files were.
- Duplicates are found by order number only, plus the one known case. The same purchase under two order numbers
  elsewhere would not be caught.
- Not turned into an import manifest. Review answers from the D1 page are still not merged into the notes.

### For Ethan to check

1. In the photo review: the one open family-account order.
2. In the photo review: the earliest photo of the one demo match I am not sure of, to see if it predates the order.
   I have one copy, so it goes in from the photo and the order is not uploaded.
3. One preorder, still waiting.

**Model:** Claude Sonnet 5.5. **Hours:** 1.5 (14:50 to 16:59, two pauses over 15 minutes removed; 1 h 26 min measured). **OpenAI spend:** $0.
