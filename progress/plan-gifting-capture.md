## GC: plan purchase capture, gift lists, wishlists and sending between accounts (done)

Branch `plan-gifting-capture`, from main at 2703396 (in its own worktree, since the main folder held another
session's uncommitted work). Plan session: no app code. Migration: none. Intake prompt: unchanged.

### What was done

- **[GIFTING_CAPTURE_PLAN.md](../docs/GIFTING_CAPTURE_PLAN.md):** forwarding receipts (and uploading them) into order
  cards in Review; gift lists from idea to bought to given; ownership history with Given, Sold and Gone, and Items'
  Show filter; wishlists gathered into lists for occasions; sharing lists with connected accounts or by a link, with
  marks the database hides from the owner until the reveal (the RLS policy written out, and the DB tests that must
  prove it); profiles, usernames, QR codes and connections; offers and one-use claim links that copy a thing's record and
  photos into another account; and how each holds at 100k users.
- **Sessions:** GC0 (mockups) to GC9 (scale check), 46 plan hours, 9 migrations, in three phases: one
  account first (GC1 to GC3), then capture (GC4, GC4e, GC4b, GC5 after the deploy), then between accounts (GC6 to GC9).
- **Screens needing mockups:** eight groups, listed in the plan; all wait for GC0 and the batch E map session.

### Decided here (tell me if you want it the other way)

- **Designed from the prompt's list, not the chat it names.** That chat wasn't visible to this session; where it
  decided differently, it wins.
- **The reveal is a time test inside the RLS policy** (`reveal_at <= now()`), so nothing has to run at the reveal and
  nothing fans out on Christmas morning.
- **A bought gift never becomes an item**; it stays a gift idea, and can be sent to the recipient's account.
- **What crosses accounts is a copy made at sending**, never a live link; price, place, notes, givers and occasions
  never cross.
- **No account directory**: accounts meet only by an exact username, a QR code or an invite link, each a request.
- **Forwarding, not mailbox sign-in**, for receipts: no restricted scopes or outside security assessment, and the owner
  picks each email. Mail from unapproved senders is held unread, so it costs no AI.
- **The existing, unused `wishlist` table is built on** (a new migration alters it) rather than replaced.
- **Ethan answered 14 questions** (2026-12-10, in the plan's "Ethan's answers"). His own additions: each giver sets
  when their mark shows; a gift given **wrapped** stays hidden in the recipient's account (contents and photos) until
  its date, opened early only if the giver allows; **usernames and a QR code** to connect (exact lookup, each a
  request), with connections then picked from a list; giving to a stranger as a request. These added 3 plan hours to
  GC6 to GC8. Only the inbound mail service is still open (GC5).

### Checks

- Read: PROGRESS.md "Later", DESIGN.md "Data model (ERD)" and "Security, scaling and costs", VISUAL_DIRECTION.md "The
  item page" and Items' occasions and people paragraphs (the prompt's "§4" is Icons; the item page is in §7),
  BATCH_E_PLAN.md E6 and its answers, the schema of `people`, `occasions`, `items` and `wishlist`, and the account
  deletion trigger fix.
- Hours check: 12 sessions sum to 46.0.

### Not checked, and not done

- No mockups (GC0 does them, after the map session). Provider prices and model prices are estimates to check at build
  time. No query was run at scale (GC9).

### For Ethan to check

1. Read "Ethan's answers" in the plan and check each reads as you meant it.
2. Say where anything differs from what the earlier chat decided.

**Model:** Opus 5.5. **Hours:** 0.5 (Dec 9 18:46 to 18:54 MST, then Dec 10 09:15 to 09:22 and 09:41 to 09:50 for the answers; pauses over
15 minutes removed). **OpenAI spend:** $0.
