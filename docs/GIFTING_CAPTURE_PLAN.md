# Gifting and purchase capture (GC): plan

Plan session GC, 2026-12-09. No app code. Covers six features that share one idea: **a thing's life before it
reaches Items and after it leaves**:

| Part | What it does for the owner |
|---|---|
| Purchase capture | Forward an order email (or upload a receipt), and its lines come back as cards to check, like photos do |
| Gift lists | Ideas for each person and occasion, from idea to bought to given, with what you spent and what you gave before |
| Ownership history | A thing you gave away, sold or lost keeps its record and history; Items hides it unless you pick **Given** |
| Wishlists | Your wants, gathered into lists for an occasion ("Birthday 2027"), shared with people or by a link |
| Hidden marks | People you share a list with mark what they'll get; **the database hides the marks from you** until the reveal |
| Offers and claim links | Send a thing's record (photos, facts, history) to another account, or hand out a link anyone can claim once |

Written from the session prompt's list and today's docs. The chat that list came from was not available to this
session, so **where it decided something differently, the chat wins**: say so and this file changes. Ethan
answered this plan's questions on 2026-12-10 ([his answers](#ethans-answers-2026-12-10)); they are built into every
section below.

**The look:** every screen here is new or changes Items, so each needs mockups and a dated change to
`VISUAL_DIRECTION.md` before it is built (CLAUDE.md D).

**Where it lives** (batch E's map, 2026-12-11; [the map](BATCH_E_PLAN.md#the-apps-map-decided-2026-12-11)): the tabs
are **Items · Collections · Sets · Wanted**. **Wanted** holds both halves of this plan's lists: **For me** (wants,
lists for occasions, a set's missing pieces: GC3) and **For others** (gift ideas: GC2), a `Segmented` at its top.
The Wanted tab joins the bar when GC3 is built. People and occasions stay pages reached from Items' groupings (no
People tab). Lines that ask something of you ("Waiting for you", GC6 and GC8) join Items' **notice line**, beside
Review and due back.

## Rules every part keeps

- **Nothing lands in an account without its owner's yes.** A receipt's lines are cards; a revealed gift is "Add to
  Items"; an offer is Accept or Decline. Another person, the model and the server never write an item for you.
- **The model never writes.** Receipt text is data, never instructions; its answer is schema-checked and shown as a
  card. Text in an email that says "mark this confirmed" is just text.
- **Private stays private across accounts.** What crosses to another account is a **copy**, chosen at the moment of
  sending (catalog facts, chosen photos, optionally a name-and-years history), never a live link into your rows.
  Price paid, where it is kept, notes, givers and occasions never cross.
- **No directory.** Nobody can browse accounts or learn whether an email has one. Accounts meet through an exact
  username, a QR code, or an invite link, and every meeting is a request the other side accepts (or declines, or
  blocks).
- **The database enforces it**, not the app: RLS and security-definer functions that check the caller, with DB tests
  that try every path as the wrong person.
- **Every new picker searches first** (E6's chip field, CONSISTENCY_AUDIT #3): no list of every person or thing.

## Data model

New tables in **bold**; every table is owner-only by RLS unless it says otherwise, with same-owner composite keys
as today.

```mermaid
erDiagram
    ITEMS ||--o{ ITEM_EVENTS : "history (GC1)"
    PEOPLE |o--o{ ITEM_EVENTS : "given to"
    PEOPLE ||--o{ GIFT_IDEAS : "for (GC2)"
    OCCASIONS |o--o{ GIFT_IDEAS : "at"
    ITEMS |o--o{ GIFT_IDEAS : "giving one I have"
    WISHLIST ||--o{ WISH_LIST_ENTRIES : "on (GC3)"
    WISH_LISTS ||--o{ WISH_LIST_ENTRIES : "holds"
    OCCASIONS |o--o{ WISH_LISTS : "for"
    RECEIPTS ||--o{ RECEIPT_LINES : "lines (GC4)"
    RECEIPT_LINES |o--o| ITEMS : "became"
    RECEIPT_LINES |o--o| GIFT_IDEAS : "became"
    PROFILES ||--o{ CONNECTIONS : "two accounts (GC6)"
    PEOPLE |o--o| PROFILES : "account_id, my own link"
    WISH_LISTS ||--o{ WISH_LIST_SHARES : "shared with (GC7)"
    WISHLIST |o--o{ WISH_CLAIMS : "marked by a giver"
    ITEMS |o--o{ TRANSFERS : "offered (GC8)"
```

| Table | Key columns | Read by | Written through |
|---|---|---|---|
| `item_events` (GC1) | item, kind (`given`, `sold`, `gone`, `back`, `received`), on, person, occasion, amount (sold for), note, transfer | owner | `give_item()`, `mark_gone()`, `have_it_again()` |
| `items` changes (GC1, GC4, GC8) | `disposition` (null = have, `given`, `sold`, `gone`), `disposed_on`, `receipt_line_id`, `history` (jsonb, passed on) | owner | the functions above; `confirm_receipt()`; `accept_transfer()` |
| `gift_ideas` (GC2) | person, occasion, title, release or work, url, price idea, status (`idea`, `bought`, `given`, `dropped`), bought on, price paid, store, given on, item, receipt line, claim, version | owner | plain RLS writes, `give_gift()` |
| `wishlist` changes (GC3) | `status` (`wanted`, `got`, `dropped`), `got_on`, `item_id`, `note_for_givers`, `version` (the table exists since S4, unused) | owner | plain RLS writes, `got_it()` |
| `wish_lists`, `wish_list_entries` (GC3) | name, occasion, `reveal_at`, `revealed_at`, `share_token`; entries (list, want, position) | owner | plain RLS writes |
| `receipts`, `receipt_lines` (GC4) | source, status (as intake jobs), file path, message id, merchant, order ref, order date, total, proposal, prompt version; lines: name, quantity, prices, codes, kind, a for-someone hint, decision | owner | the worker (status, proposal only); `confirm_receipt()` |
| `receipt_addresses`, `receipt_senders` (GC5) | address token (hashed), active; allowed sender addresses | owner | backend (service role) and owner |
| `profiles` (GC6) | display name, time zone, `username` (optional, unique in any case) | self; connected accounts; one exact username match through `find_username()` | self |
| `connections`, `connection_invites`, `blocks` (GC6) | one row per pair (low id, high id), `status` (`requested`, `connected`), who asked; invite token (hashed), expiry, used by; who blocked whom | both of the pair; the inviter; the blocker | `request_connection()`, `accept_invite()`, `answer_request()`, `disconnect()`, `block()` |
| `people.account_id` (GC6) | my person "Sam" is that account (only while connected; unique per owner) | owner | `link_person()` |
| `wish_list_shares` (GC7) | list, account | list owner; that account | `share_list()` (connections only) |
| `wish_claims` (GC7) | want (null if removed), list it came through, list owner, claimer, status (`marked`, `bought`, `given`, `released`), snapshot of the want, `reveal_at` and whether the giver set it, `show_my_name`, given at, `wrapped`, message | **claimer; list owner only after the reveal** | `claim_wish()`, `release_claim()`, `set_reveal()`, `give_claim()` |
| `transfers` (GC8) | from, item or gift idea, to account or claim token (hashed), status (`open`, `accepted`, `declined`, `cancelled`), `wrapped`, `opens_at`, `can_open_early`, from a stranger (no connection), snapshot, photo paths, pass history, message, expires, received item | sender (status only); addressee (a wrapped one's contents only once it opens); a token holder only through `claim_preview()` | `offer()`, `open_gift()`, `accept_transfer()`, `decline_transfer()`, `cancel_transfer()` |

## 1. Ownership history and the Given filter (GC1)

- **Words** (2026-12-10): **Given** means one thing in this plan and in batch E: you gave the thing away. How a thing
  came to you is **Bought** or **A gift** (E5's split), and when it came is **Got it** (E2's sorts). Batch E's parts
  say what the Show filter hides for them: [E2](BATCH_E_PLAN.md#e2-nested-category-grouping-all-and-the-just-added-switch-a-look-change),
  [E4](BATCH_E_PLAN.md#e4-places-on-screen-a-look-change), [E5](BATCH_E_PLAN.md#e5-the-timeline-a-when-grouping-a-look-change)
  and [E6](BATCH_E_PLAN.md#e6-lending-a-migration-and-a-look-change).
- **Give, sell, lose:** the item page's More gains **Gave it away…** (to whom, a person by the chip field; when, today
  unless changed; the occasion, optional: "Christmas 2026"; a note), **Sold it…** (when, for how much, private) and
  **No longer have it…** (lost, broken, thrown out, donated: a word and a date). Each writes an `item_events` row and
  sets `items.disposition`, in one function, version-checked like every item save. **I have it again** undoes it (a
  `back` event; the history keeps both).
- **History on the item page:** a section under Details, oldest first: "Got it · Dec 2021 · from Sue" (from today's
  fields), "Lent to Sam · Mar 2025 to Apr 2025" (E6's loans), "Gave it to Sam · Dec 25, 2026 · Christmas 2026", and a
  passed-on history at the top when it came from another account (GC8): "Before you: Ethan, 2019 to 2026".
- **Where a thing you no longer have shows** (Ethan, 2026-12-10):

  | Place | A given, sold or gone thing |
  |---|---|
  | Items, search, Just added, counts and ledes | Hidden; Items' filter **Show: Have · Given · Sold · Gone · All** brings them back (Gone is lost, broken, thrown out or donated), the tile's meta line "Gave to Sam · Dec 2026" |
  | Collections and their counts, covers, a shared link | Hidden and not counted (it stays in the collection, so **I have it again** puts it back); never on a shared link |
  | Sets ("what am I missing?") | Not counted as had; a piece filled by hand with it shows as missing again |
  | An occasion's or a person's page (how I got it) | Still there, with "Given to Sam" in the meta line; its thank-yous are still owed |
  | Already own it? | A question, not a duplicate: "You had one. Gave it to Sam, Dec 2026" |
  | Lending ([E6](BATCH_E_PLAN.md#e6-lending-a-migration-and-a-look-change)) | A given thing can't be lent; giving a lent thing to its borrower closes the loan ("Sam keeps it") |
  | Batch E's views: Items' All and nested groups, Place grouping, a place's page, the When chart ([E2](BATCH_E_PLAN.md#e2-nested-category-grouping-all-and-the-just-added-switch-a-look-change), [E4](BATCH_E_PLAN.md#e4-places-on-screen-a-look-change), [E5](BATCH_E_PLAN.md#e5-the-timeline-a-when-grouping-a-look-change)) | Hidden and not counted unless Show says so; with Show, the When chart counts it in the month it came to you |

- **Database:** one migration: `item_events`, `items.disposition` and `disposed_on`, partial indexes for the default
  view (`(owner_id, created_at desc, id desc) where disposition is null`) and the Given view, and every read that lists
  or counts things taking `disposition is null` by default: the Items list, `grouping_things`, `collection_summaries`,
  `collection_things`, `collection_inside`, `shared_collection_tree` (always), `set_progress`, `works_i_own`,
  `owned_matches` (returns the disposition instead of hiding it), `people_summaries`, and batch E's reads that are in
  by then (E3 and E4's place counts and a place's page, E5's When chart, E6's Lend). The list of reads is the risk:
  the session greps for every `from public.items` in the migrations and lists each in the record.

## 2. Gift lists, idea to given (GC2)

- **One gift idea per row:** for a **person** (today's `people`, the same ones who give to you), at an **occasion**
  (optional; today's `occasions` hold both what you got and what you gave at Christmas 2026), a title, and optionally a
  release or work from the catalog, a store link, a price idea. Its status moves **Idea → Bought → Given** (or Dropped):
  Bought records when, where and the price paid (private); Given records the date.
- **Giving one you have:** on an item, **Gave it away…** (GC1) can say "for Sam's birthday" and makes a given gift
  idea that points at the item, so the person's gift history includes regifts and hand-me-downs.
- **Where it shows:** a **person's page** gains "Ideas for ‹name›" (open ones) and "Gave to ‹name›" (history, newest
  first, so you don't give the same thing twice); an **occasion's page** gains a "Giving" section, grouped by person
  ("Mom · 2 of 3 bought"), with the occasion's spent total; and one **Gifts** list across occasions (open ideas first,
  grouped by occasion, then person): **Wanted · For others** (the map, 2026-12-11), its + **New gift idea**.
- **Budgets** per person or occasion are Later; GC2 shows what was spent.
- **A bought gift is not an item:** it was never yours to keep, so it stays a gift idea and never enters Items. If the
  person has an account (GC6), **Given** offers **Send it to Sam's Provenance** (GC8).

## 3. Wishlists, and lists for occasions (GC3)

- **Wants:** the `wishlist` table (in the schema since S4, never used) is "Wanted": a release ("this steelbook"), a
  work ("any copy"), or a name and a link. Added from the Search page's **Want it** ([E7](BATCH_E_PLAN.md#e7-one-search-a-look-change-from-the-map-2026-12-11)), a set's missing piece
  (**Want it** on its tile), or by hand. `notes` stay private; **Note for givers** ("size M", "the blue one") is what
  people you share with see. **I got it** marks it got and links the item (the add form, prefilled), so it leaves the
  list.
- **Lists:** a `wish_lists` row is a named list, optionally for an occasion ("Birthday 2027" on the occasion
  Birthday 2027), holding wants in an order. A want can be on several lists (Birthday and Christmas); a mark on it
  (GC7) counts on all of them, so nobody buys it twice.
- **The list's reveal date** is set here, used in GC7: by default the day after the occasion's date, at midnight in
  the owner's time zone (GC6's profile; until then the browser's); **Reveal now** sets `revealed_at`. It is the
  starting date for each mark; **each giver can move their own** (GC7). A list with no occasion has no date: its marks
  show when the giver says the gift was opened, or on Reveal now.
- GC3 is single-account: lists, wants, I got it, Want it from a set. Sharing is GC7.

## 4. Sharing lists, and hidden marks (GC7)

**Sharing:** with **people** (accounts you are connected to, GC6: `wish_list_shares`) or by **a link** (`share_token`,
as collections have; rotating it stops the old link). A link viewer who is signed out sees the list (each want's name,
release title, edition and format, note for givers, store link, priority; never prices paid or private notes) and
**Log in to mark one**. Marks need an account (Ethan, 2026-12-10): a mark from someone signed out could be made by
anyone with the link, and the owner, who can't see marks, would never know.

**Marking:** a giver taps **I'll get this** (`claim_wish()`: checks the caller can see the list and isn't its owner;
one live mark per want by a unique partial index, so two givers at once get one winner and "Someone just marked
this"). Other givers see "Someone's getting this", or the giver's name if **that giver chose** to show it (Show my
name to other givers, off at first; Ethan, 2026-12-10). The giver can **Unmark**, then **Bought** and **Given**, and
the mark makes a gift idea in the giver's own account (GC2) for that person, so their gift list tracks it.

**Each giver's reveal date** (Ethan, 2026-12-10): a mark starts with the list's date (the day after the occasion) and
its giver can move it, earlier or later, when a gift comes sooner or later ("Show them on…"). Changing the list's date
moves only the marks still on it; a date a giver picked stays. The owner's **Reveal now** still shows everything.

**Given, open or wrapped** (Ethan, 2026-12-10): marking Given asks how it was handed over:
- **Opened:** the mark reveals now (there is nothing left to spoil).
- **Wrapped, opens on ‹date›:** the giver's records say given, but the mark stays hidden until its date. If the giver
  also sends it to the owner's account (GC8), it arrives as a **wrapped gift**.

**The rule that hides marks from the owner**, in the database:

```sql
-- wish_claims: the claimer sees their own; the list's owner only after the reveal. Nobody else reads the table.
create policy wish_claims_claimer on public.wish_claims for select to authenticated
  using (claimer_id = (select auth.uid()));
create policy wish_claims_revealed on public.wish_claims for select to authenticated
  using (list_owner_id = (select auth.uid()) and reveal_at <= now());
-- No insert, update or delete policies: claim_wish(), release_claim(), set_reveal(), give_claim() and reveal_now()
-- do the writes. Given and opened sets reveal_at to now(); given and wrapped leaves it.
```

- **The reveal is a time test in the policy**, so nothing runs at midnight on Christmas: at `reveal_at` the rows
  simply become readable. `reveal_at` starts from the list it came through; the giver moves it (`set_reveal()`), the
  owner's date change moves the marks still on the list's date, and Reveal now moves them all (functions that update
  marks without returning them to the owner).
- **Other givers** never read the table: `wish_list_for_giver(list)` (security definer) returns each want with
  `taken` (someone else has a live mark), the giver's name only where they chose to show it, and `mine`, and
  **refuses the list's owner**.
- **Nothing on the owner's side changes when a want is marked:** no count, no order, no status. Deleting or changing
  a marked want succeeds as usual; the mark keeps a snapshot, and the giver sees "Taken off the list" or "Changed since
  you marked it".
- **Paths that bypass RLS:** the backend's service role serves link views (as shared collections do). Those paths
  never read `wish_claims`; a signed-in link viewer marks through a user-token call, so the owner check applies.
  Realtime stays off for the table. The code review greps for every read of `wish_claims`.
- **The limit, said plainly:** this stops accidents and curious clicks, not an owner who makes a second account and
  opens their own link. That is spoiling yourself on purpose.
- **After the reveal:** the owner's list shows **Who got you what**: each want, who marked it (their display name, or
  your person linked to that account), and **Add to Items**: the add form prefilled (the release, the list's occasion,
  that person as the giver, so the thank-yous follow the occasion's switch). The want becomes got. If the giver sent
  it (GC8), Accept does the same with their photos.

**DB tests, each as the wrong person:** the owner reads no marks before the reveal through the table, every function,
the list views and the link; reads them after `reveal_at` and after Given; the owner calling the giver view is
refused; an account the list isn't shared with sees nothing; two marks at once give one; deleting a marked want keeps
the mark for the giver; moving the date earlier reveals; a giver's own date survives the owner changing the list's;
given and wrapped stays hidden, given and opened reveals; a wrapped gift's contents and photos stay unreadable to the
recipient until it opens (unless the giver allowed opening early); deleting either account works (the trigger lesson of
`20261204224000_auth_delete_triggers.sql`: cross-account cleanup runs as security definer).

## 5. Accounts that know each other (GC6)

Accounts today have only an email (Supabase's sign-in); there is no name or username anywhere. GC6 adds them.

- **Profiles:** a display name (1 to 60) and a time zone, made at sign-up (from the email's name part, changeable in
  the account sheet), and an optional **username** (`@ethanh`: 3 to 30 letters, digits, dots and underscores, unique in
  any case). Read by yourself and connected accounts; the name also shows to someone you send an offer or a shared
  list to, through those functions. An account without a username is reached only by invite link.
- **Three ways to meet, each a request** (Ethan, 2026-12-10):
  - **Exact username:** type someone's whole username; `find_username()` returns that one account (display name and
    username) or nothing. No partial search or browsing, so nobody can list accounts; rate-limited (20 lookups an
    hour) so nobody can try name after name.
  - **QR code, as Venmo has:** the account sheet shows **My code**, a QR holding a link to your username
    (`/u/<username>`). **Scan a code** in the app (the barcode scanner, which reads QR) or a phone's own camera opens
    that account with **Connect**.
  - **Invite link:** **Invite someone** makes a link (random, stored hashed, 14 days, one use) to text however you
    like; it works for someone with no account yet, after they make one.
  Each sends a request; the other side sees it on a "Waiting for you" line with **Accept**, **Decline** and **Block**.
  A blocked account can't find you, request, share with you or send you anything. Up to 20 open requests per account.
- **Your connections** are a list (in the account sheet, and in every picker that shares or sends): after connecting
  you pick them, never type their username again.
- **Linking a person:** on a person's page, **This is ‹display name›'s account** (only for a connection) sets
  `people.account_id`, your own private note, used to prefill givers at a reveal and the addressee of an offer.
- **Disconnecting** removes the list shares between you and cancels open offers; marks and given gifts stay. Email
  invites are Later (they need outbound mail and care not to reveal who has an account).

## 6. Offers and claim links (GC8)

- **Send to someone…** on an item's More (and **Send it to their Provenance** on a given gift): to a **connection**,
  to **a username** you aren't connected with, or as a **claim link** (anyone who opens it and signs in can take it,
  once). The sheet picks **which photos**, whether to **pass on its history** (your display name and the years you had
  it; off by default, Ethan 2026-12-10), and a message.
- **Giving to a stranger** (Ethan, 2026-12-10; a Facebook Marketplace hand-off, say) never needs a connection. A
  **claim link** pasted into the chat is easiest (no username needed, works before they have an account). **By
  username**, it arrives under **From people you don't know** with Accept, Decline and Block, at most 5 a day from one
  sender; accepting doesn't connect you.
- **Wrapped gifts** (Ethan, 2026-12-10): a gift given wrapped (from a wishlist mark or a gift idea) can be sent with
  **Opens on ‹date›** (the mark's reveal date, else the day after the occasion). The recipient sees only a wrapped tile,
  "A gift from Sam · opens Dec 25": no name of the thing, no photo. `claim_preview()` and the offer's page return the
  snapshot only once `opens_at` has passed, and **the photos are not copied into the recipient's folder until it
  opens** (their own folder is theirs to read). **Open early** shows only if the giver ticked "They can open it early"
  (off at first). On opening, Accept or Decline as below; a wishlist mark it came from reveals at the same moment.
- **What crosses** is a snapshot made when you send: name, category, release, condition, sealed, the category fields
  that describe the product, the chosen photos. Never price paid, where it is kept, notes, givers or occasions.
- **The recipient** sees "Ethan is giving you ‹thing›" (a line on Items, like the Review line, and the offer's page):
  **Accept** opens the add form prefilled (they pick the occasion and confirm the giver: their person linked to your
  account, or a new person with your display name), or **Decline**. A claim link opened signed out shows the offer
  (one photo, signed for ten minutes) and Log in.
- **Accepting** (`accept_transfer()`, security definer): locks the offer, checks it is open, not expired, for the
  caller (or the token matches) and not from the caller; inserts the item in the caller's account; marks the sender's
  item given (GC1, with a `received`/`given` event on each side); closes the offer. First accept wins; the second gets
  "Someone already took this". The photos are **copied** inside the private bucket by the backend after the commit
  (Storage's server-side copy, so no bytes pass through it), each copy idempotent, retried by the worker if it fails;
  the tile says "Copying photos" until done. Cutouts and framing come along.
- **Who can be sent to:** connections, the owner of a list you marked a want on, a username (as a request from a
  stranger), or whoever you hand a link to; never an account that blocked you. Up to 20 open offers per account; links
  expire in 14 days (changeable) and can be cancelled.

## 7. Forwarding receipts (GC4, GC5)

**The flow:** forward an order confirmation to your own address (`r-<random>@<inbound domain>`, in the account sheet
with Copy and **Make a new address**), or upload a receipt (a PDF, a photo or screenshot of a paper one, a saved
email) from the Add items sheet. Either becomes a `receipts` row the worker reads, like a photo. Review shows an **order
card**: the store, date, order number, total, and a row per line with its price and a choice: **Mine** (becomes an
item, price paid, got on the order date, where from the store), **A gift for…** (becomes a bought gift idea for that
person, GC2), or **Skip**. A line of 3 makes three items for things (each has its own condition and place) and one
for a set or pack the line names as one, changeable on the card (Ethan, 2026-12-10). Default ticks come from the
line's kind: things and digital games Mine; supplies, food,
services and gift cards Skip; a line shipped to another address or with gift options, A gift for. Save makes them in
one transaction (`confirm_receipt()`), each line linked back, so the item page shows "Bought at Target · Dec 3 · order
#…" and **View receipt**.

**Items with no photo yet:** a receipt item shows its category on the tile until a photo is added. GC4b makes the
photo meet its receipt: when a later review card looks like a waiting receipt item (Already own it?'s match, its
question), **Add these photos to it** saves the photos onto that item instead of making a new one.

**The model:** the receipt's text (email text with scripts and images stripped; PDF text; a photo through the vision
model) goes to Luna with a strict schema: store, order ref, date, currency, total, lines (name, quantity, unit and line
price, codes printed on it, kind, shipped-to-another hint). It never invents a code; a doubt is a question on the card.
Its own prompt version, a fake for local work (`--fake`, fixtures), and an eval (GC4e).

**Forwarding safely (GC5):**
- The inbound mail service verifies SPF, DKIM and DMARC and posts to a signed webhook; the backend checks the
  signature, the address token (stored hashed), and that the **From** passes DMARC and is the account's own email or
  an address the owner approved. Mail from any other sender is **held, not read** (no AI spend): the account sheet says
  "2 emails from other addresses were held" and **Accept emails from x@y** approves one. Held mail is deleted after 7
  days, at most 20 kept.
- The webhook only stores and queues (under 200 ms); the provider's retries are made harmless by a unique
  (owner, message id). The same order forwarded twice (unique per owner, store and order ref) says "Already have this
  order".
- Kept (Ethan, 2026-12-10): the parsed receipt and PDFs until the owner deletes them; the email's cleaned text for 90
  days.
- Size caps: 2 MB a message; PDFs up to 5 MB kept; other attachments dropped. Remote images are never fetched (they are
  tracking pixels).
- A daily cap per account (30 receipts, shown like the photo count).
- Needs the deployed backend (S16) and a domain with MX records; locally, `scripts/post_fake_email.py` posts a signed
  fixture.
- **Why forwarding, not reading the mailbox:** reading Gmail or Outlook through their sign-in needs restricted scopes
  and, for Gmail, a yearly outside security assessment once an app has many users; forwarding needs neither, and the
  owner chooses each email.

## Scale to 100k users

**Assumptions:** 100k accounts, 20k active a week, 500 things each on average (50M item rows), 2 receipts a month per
active account with five times that in late November and December, a third of accounts with lists, marks peaking on
Christmas Eve, and offers rare.

| Concern | How it holds |
|---|---|
| Items at 50M rows | Every read is by `owner_id`; the default view's partial index skips given things; RLS uses `(select auth.uid())` so it is checked once per query, not per row |
| Cross-account policies | Only through small, indexed tables (`connections` on both ids, `wish_list_shares (account_id, list_id)`, `transfers (to_account) where status = 'open'`) and stable security-definer helpers that look up one row by key; never a join across owners' items |
| The reveal | A time test in the policy: no job, no fan-out at midnight |
| Two givers, one want; two people, one link | A unique partial index (marks) and a row lock (offers): contention is per want or per offer, never global |
| Claim links | 128-bit random tokens stored hashed; the preview is rate-limited per IP; one use; expiry |
| Usernames and QR codes | Exact lookup on a unique index of the lower-cased username; 20 lookups an hour per account; requests and stranger offers capped; blocks checked in every function that reaches another account |
| Wrapped gifts | The same time test as marks (`opens_at <= now()`), inside the functions that return a transfer; photo copies start only on opening, so Christmas morning spreads them over the day as people open |
| Receipt bursts | The webhook writes one row and returns; workers claim with `SKIP LOCKED` ([LOAD_TEST](LOAD_TEST.md) shows the pattern) and scale by adding workers; per-account caps and a global daily spend cap |
| Photo copies on accept | Server-side Storage copies, retried by the worker; never through the backend's memory |
| "Waiting for you" (offers, shares) | A count on page open from the partial index; no realtime fan-out |
| Account deletion | Cascades across accounts (marks, offers, connections, shares) run as security definer, tested with a large account |
| Connections to the database | The backend through Supabase's pooler; a few worker connections |

**Costs to check at build time** (prices change): a text receipt is about 3,000 to 6,000 tokens in and 500 out, about a
tenth of a cent with a small model; 200k a month is then roughly $200, and the photo and paper path costs more per
receipt. Inbound mail is priced by volume per provider. Storage: keep cleaned email text (about 10 KB) and PDFs, not
raw mail. The database needs more than Supabase Pro's base compute at 50M items; that is the photo app's scale, not
this plan's.

**GC9 proves it:** synthetic data at full size for the new tables (100k profiles, 500k connections, 1M wants, 200k
marks, 100k offers) and one 5,000-item account; `explain analyze` on every new policy and function; 100 marks on one
want at once; 50 accepts of one link at once; a webhook burst of 50 a second with four fake workers. Results in
`docs/GIFTING_SCALE.md`.

## Phases and sessions

Plan hours (estimates, never logged as actual). Every build session meets CLAUDE.md G, with `/code-review high`
(each touches migrations and RLS; GC4 and GC4b touch intake).

| Session | Phase | Type, model | Needs | Plan h | Migration |
|---|---|---|---|---|---|
| **GC0** The mockups and the spec change | 0 | Plan, Opus | the map (settled 2026-12-11) and E's mockup session (Wanted's icon) | 2.5 | none (spec change in VISUAL_DIRECTION) |
| **GC1** Ownership history and Given | 1: one account | Build, Opus | GC0; after E1 (both change Items' reads) | 4.5 | `<ts>_item_history.sql` |
| **GC2** Gift lists | 1 | Build, Opus | GC1 | 4 | `<ts>_gift_ideas.sql` |
| **GC3** Wishlists and occasion lists | 1 | Build, Opus | GC0 (Want it from the Search page waits for E7); adds the Wanted tab to the bar | 3.5 | `<ts>_wish_lists.sql` (alters `wishlist`) |
| **GC4** Receipts by upload, the order card | 2: capture | Build, Opus | GC2 (A gift for…) | 5 | `<ts>_receipts.sql` |
| **GC4e** Receipt eval | 2 | Eval, Sonnet | GC4 | 1.5 | none; `docs/RECEIPT_EVAL.md`, about $0.05 to $0.20 |
| **GC4b** A photo meets its receipt | 2 | Build, Opus | GC4 | 2.5 | maybe none (an AO change) |
| **GC5** Forwarding by email | 2 | Build and Cloud/ops, Opus | S16 deploy, a domain, the provider chosen | 3.5 | `<ts>_receipt_inbox.sql` |
| **GC6** Profiles, usernames, QR codes, connections | 3: between accounts | Build, Opus | GC1 | 5 | `<ts>_profiles_connections.sql` |
| **GC7** Shared lists, hidden marks, givers' dates | 3 | Build, Opus | GC3, GC6, GC2 | 5.5 | `<ts>_wish_sharing.sql` |
| **GC8** Offers, claim links, wrapped gifts, strangers | 3 | Build, Opus | GC6, GC1 (GC7 for sending a marked gift) | 6 | `<ts>_transfers.sql` |
| **GC9** Scale check at 100k | 3 | Eval, Opus | GC7, GC8 | 2.5 | none; `docs/GIFTING_SCALE.md` |
| | | | | **46** | 9 migrations |

- **Order:** GC0 → GC1 → GC2 → GC3 → GC4 → GC4e → GC4b; GC6 → GC7 → GC8 → GC9 once phase 1 is in; GC5 whenever S16
  is deployed. Phase 1 can run as a batch (CLAUDE.md K): three parts on stacked branches, one account, fakes only, $0.
- **Phase 3 is not opened to other people until GC9 passes** and Ethan has walked it with two accounts on two
  devices.
- **Migrations:** each a new timestamped file, never an edit; each cloud push after a dry run and Ethan's yes. GC1's
  and GC3's change functions other screens use, so each is pushed soon after its merge (a merged, unpushed migration
  breaks the local app against the cloud).
- **E6 (lending) and GC1** both touch the item page's history and Items' top; whichever lands second adds "a given
  thing can't be lent" and "Sam keeps it".

## Screens needing mockups (GC0)

Each at 375 and 1280 px, built from today's components ([BATCH_E_PLAN](BATCH_E_PLAN.md#built-from-what-the-app-already-has-checked-2026-12-09)):

1. **Gave it away / Sold it / No longer have it** sheets, and the item page's **History** section (GC1).
2. Items' **Show** filter and a given tile's meta line (GC1).
3. **Gift ideas:** the gift sheet (Idea → Bought → Given), a person's "Ideas for" and "Gave to", an occasion's
   "Giving", and the Gifts list (GC2).
4. **Wanted and a list:** a want's sheet (with Note for givers), a list for an occasion, Want it on a missing piece,
   I got it (GC3).
5. **The order card** in Review, a receipt item's tile with no photo, the item page's "Bought at" row and the receipt
   view (GC4); the account sheet's forwarding address and held senders (GC5).
6. **Meet and connect:** the username field in the account sheet, **My code** (the QR) and **Scan a code**, finding
   by username, the invite link sheet, a request (Accept, Decline, Block), your connections, linking a person to an
   account (GC6).
7. **Sharing a list** (connections and link), **the giver's view** (I'll get this, Someone's getting this or a name,
   Show my name, Show them on…, my marks), Given (Opened or Wrapped), the signed-out link page, and **Who got you
   what** after the reveal (GC7).
8. **Send to someone…** (a connection, a username, a link; Opens on, They can open it early), the recipient's offer
   (Accept, Decline), **the wrapped tile**, **From people you don't know**, the claim link page signed out, and the
   "Waiting for you" part of Items' notice line (GC8).
9. **The Wanted tab** (the map, 2026-12-11) at 375 and 1280 px: For me and For others, the + for each, the tab in the
   bar and the rail with the icon E's mockup session draws, and its empty states (no wants yet; no ideas yet).

Icons: today's **gift** marks gift ideas and marks; anything new (a send arrow, say) is decided in the mockups.

## Ethan's answers (2026-12-10)

Asked in the plan session; the sections above are written to them.

| # | Question | Answer |
|---|---|---|
| 1 | Marking from a shared link: must the giver sign in? | **Yes.** Viewing needs no account; marking does |
| 2 | Do other givers see who marked a want? | **The giver chooses** (Show my name, off at first); else "Someone's getting this" |
| 3 | When does a mark reveal by itself? | **Each giver sets their own date**, starting at the day after the occasion, so a gift coming sooner or later shows at the right time; the owner's Reveal now still shows all |
| 4 | Does Given reveal a mark? | **The giver says how it was handed over:** opened reveals now; **wrapped** stays hidden until its date, and sent to the owner's account it arrives as a wrapped gift (Ethan's idea) |
| 5 | Opening a wrapped gift early | **Only if the giver allows it** |
| 6 | A given thing in collections and sets | **Hidden and not counted**, kept in the collection so "I have it again" restores it |
| 7 | Items' filter | **Have · Given · Sold · Gone · All** |
| 8 | A receipt line of 3 | **Three items for things, one for a set or pack**, changeable on the card |
| 9 | How long receipt email is kept | **The text 90 days; PDFs and the parsed receipt until deleted** |
| 10 | Pass on history with an offer | **Off by default**, ticked per offer |
| 11 | How accounts meet | **Exact username, a QR code (as Venmo), or an invite link**, each a request; connections are then picked from a list (Ethan's idea: usernames and QR codes are new, since accounts have only an email today) |
| 12 | Giving to someone you aren't connected with | **Allowed, as a request** under "From people you don't know" (a Marketplace hand-off); a claim link works too |
| 13 | Where Gifts and Wishlist live | **The map session** decides, with the other tabs. Decided 2026-12-11: **one Wanted tab**, For me · For others |
| 14 | Which inbound mail service | Still open: chosen in GC5 by DMARC verdicts, signed webhooks, price at a million a month and terms (Postmark, Mailgun, SendGrid, Cloudflare Email Workers) |

## Later (from this plan)

- Budgets per person and occasion; gift ideas for a group ("the Smiths").
- Several givers chipping in on one want; quantities on wants ("plates, 8").
- Price tracking on wanted releases (a line on a want, in Wanted · For me; only from sources whose terms allow it).
- Email invites and notifications (an offer, a share, a reveal); phone reminders.
- Things lent to you, and joint ownership (E's Later), built on GC6's connections.
- Reading receipts already in a mailbox in bulk (D5a's tooling did this for Ethan once, by hand).
- Affiliate links on wants (DESIGN.md's business model), only where a store's terms allow it.
